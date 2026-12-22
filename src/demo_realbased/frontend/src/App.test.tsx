import { act, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { StrictMode } from 'react'
import { MemoryRouter } from 'react-router'
import { beforeEach, expect, test, vi } from 'vitest'
import type { CategoryNode, SessionEvent } from './api.ts'
import App from './App.tsx'
import { makeItem, makeRecommendation, stubServer } from './test-server.ts'

const CATEGORIES: CategoryNode[] = [
  { category_id: 140, parent_id: null, name: 'Điện tử', item_count: 90, in_stock_count: 9, event_count: 5 },
  { category_id: 1532, parent_id: null, name: 'Thời trang', item_count: 80, in_stock_count: 8, event_count: 4 },
  { category_id: 1051, parent_id: 140, name: 'Laptop', item_count: 30, in_stock_count: 3, event_count: 3 },
]

/** Máy chủ giả giữ trạng thái phiên như backend thật. */
function startServer() {
  const events: SessionEvent[] = []
  const calls = stubServer({
    'GET /api/health': () => ({ instance: 'test', demo_now: Date.UTC(2015, 8, 8) }),
    'GET /api/categories': () => CATEGORIES,
    'GET /api/items': () => ({ items: [makeItem(1), makeItem(2, { available: false, price: null })], total: 50 }),
    'GET /api/items/1': () => makeItem(1),
    'GET /api/items/1/similar': () => [makeRecommendation(7, { source: 'content', explanation: 'Cùng danh mục, trùng 9/12 thuộc tính với Laptop #1' })],
    'POST /api/session': () => undefined,
    'DELETE /api/session': () => void events.splice(0),
    'GET /api/session/events': () => events,
    'POST /api/session/events': (_url, init) => {
      const sent = JSON.parse(init.body as string) as { item_id: number; event: SessionEvent['event'] }
      events.push({ item: makeItem(sent.item_id), event: sent.event })
    },
    'GET /api/session/recommendations': () => [makeRecommendation(100 + events.length)],
  })
  return { calls, events }
}

function openPage(path: string) {
  render(
    <StrictMode>
      <MemoryRouter initialEntries={[path]}>
        <App />
      </MemoryRouter>
    </StrictMode>,
  )
}

beforeEach(() => localStorage.clear())

test('luôn báo tên sản phẩm là giả lập và mốc dữ liệu', async () => {
  startServer()
  openPage('/')

  expect(await screen.findByText(/Dữ liệu tính đến hết ngày 07\/09\/2015/)).toHaveTextContent('giả lập')
})

test('chọn danh mục và chỉ hàng còn thì gọi API với đúng bộ lọc', async () => {
  const { calls } = startServer()
  openPage('/')

  await userEvent.click(await screen.findByRole('link', { name: /Điện tử/ }))
  await userEvent.click(screen.getByRole('checkbox', { name: 'Chỉ hàng còn' }))

  await waitFor(() => expect(calls).toContain('GET /api/items?category_id=140&in_stock_only=true&offset=0&count=24'))
  expect(screen.getByRole('link', { name: 'Laptop 3' })).toBeInTheDocument()
  expect(screen.queryByRole('link', { name: /Thời trang/ })).not.toBeInTheDocument()
})

test('sản phẩm hết hàng và chưa có giá được ghi rõ', async () => {
  startServer()
  openPage('/')

  const card = await screen.findByRole('link', { name: /Laptop #2/ })
  expect(card).toHaveTextContent('Hết hàng')
  expect(card).toHaveTextContent('Chưa có giá')
})

test('mở sản phẩm chỉ ghi một lượt xem, gợi ý đổi sau khi thêm vào giỏ', async () => {
  localStorage.setItem('personalization', 'granted')
  const { events } = startServer()
  openPage('/items/1')

  const next = await screen.findByRole('region', { name: 'Gợi ý tiếp theo trong phiên của bạn' })
  expect(await within(next).findByText('Laptop #101')).toBeInTheDocument()
  expect(events.map(({ event }) => event)).toEqual(['view'])

  await userEvent.click(screen.getByRole('button', { name: 'Thêm vào giỏ' }))

  expect(await within(next).findByText('Laptop #102')).toBeInTheDocument()
  expect(events.map(({ event }) => event)).toEqual(['view', 'addtocart'])
  expect(within(next).getByText('40/100 phiên tương tự có sản phẩm này')).toBeInTheDocument()
  const similar = screen.getByRole('region', { name: 'Sản phẩm có thuộc tính tương đương' })
  expect(within(similar).getByText(/trùng 9\/12 thuộc tính/)).toBeInTheDocument()
})

test('chưa đồng ý thì không ghi thao tác nào; đồng ý rồi mới ghi', async () => {
  const { calls, events } = startServer()
  openPage('/items/1')

  const banner = await screen.findByRole('complementary', { name: 'Đồng ý cá nhân hoá' })
  expect(await screen.findByRole('button', { name: 'Thêm vào giỏ' })).toBeDisabled()
  expect(calls.filter((call) => call.startsWith('POST'))).toEqual([])

  await userEvent.click(within(banner).getByRole('button', { name: 'Đồng ý' }))

  await waitFor(() => expect(events).toHaveLength(1))
  expect(banner).not.toBeInTheDocument()
})

test('tắt cá nhân hoá thì xoá phiên', async () => {
  localStorage.setItem('personalization', 'granted')
  const { calls, events } = startServer()
  openPage('/items/1')
  await waitFor(() => expect(events).toHaveLength(1))

  await userEvent.click(screen.getByRole('checkbox', { name: 'Cá nhân hoá' }))

  await waitFor(() => expect(events).toHaveLength(0))
  expect(calls).toContain('DELETE /api/session')
  expect(localStorage.getItem('personalization')).toBe('denied')
})

test('phát lại phiên: báo thứ hạng khi trúng, báo trượt khi không có trong 20 gợi ý', async () => {
  stubServer({
    'GET /api/replay': () => ({
      sessions: [{ session_id: 5, event_count: 3 }],
      hit_rate: 0.5575,
      mean_reciprocal_rank: 0.351,
      prediction_count: 36925,
      test_session_count: 15003,
    }),
    'GET /api/replay/5': () => ({
      items: [makeItem(1), makeItem(2), makeItem(3)],
      steps: [
        { recommendations: [makeRecommendation(9), makeRecommendation(2)], next_item: makeItem(2), rank: 2 },
        { recommendations: [makeRecommendation(9)], next_item: makeItem(3), rank: null },
      ],
      dropped_events: 0,
    }),
  })
  openPage('/replay?step=abc')

  expect(await screen.findByText(/trúng, đứng thứ 2/)).toBeInTheDocument()
  expect(screen.getByText('55,8%')).toBeInTheDocument()
  const timeline = within(screen.getByRole('region', { name: 'Diễn biến phiên' }))
  expect(timeline.getByText('?')).toBeInTheDocument()

  await userEvent.click(screen.getByRole('button', { name: 'Bước tiếp' }))

  expect(await screen.findByText(/trượt, không có trong 20 gợi ý/)).toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Bước tiếp' })).toBeDisabled()
})

test.each([
  ['/?category=abc', 'Không có danh mục này.'],
  ['/?page=999', 'Trang này không có sản phẩm nào.'],
])('URL hỏng %s thì báo rõ thay vì để trống', async (path, message) => {
  stubServer({
    'GET /api/categories': () => CATEGORIES,
    'GET /api/items': (url) =>
      url.searchParams.get('category_id') === 'NaN' ? new Response(null, { status: 422 }) : { items: [], total: 50 },
    'GET /api/session/events': () => [],
  })
  openPage(path)

  expect(await screen.findByText(message)).toBeInTheDocument()
})

test('số trang và số bước không phải số thì về đầu', async () => {
  const { calls } = startServer()
  openPage('/?page=abc')

  expect(await screen.findByRole('link', { name: /Laptop #1/ })).toBeInTheDocument()
  expect(calls).toContain('GET /api/items?offset=0&count=24')
})

test('máy chủ chết lúc thêm vào giỏ thì báo là chưa ghi', async () => {
  localStorage.setItem('personalization', 'granted')
  const { events } = startServer()
  openPage('/items/1')
  await waitFor(() => expect(events).toHaveLength(1))
  vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')))

  await userEvent.click(await screen.findByRole('button', { name: 'Thêm vào giỏ' }))

  expect(await screen.findByRole('alert')).toHaveTextContent('chưa được ghi')
})

test('danh sách phiên cũ về trễ không đè lên danh sách mới', async () => {
  localStorage.setItem('personalization', 'granted')
  startServer()
  const answerNow = globalThis.fetch
  let sendLateAnswer = (_answer: Response) => {}
  let isFirstRead = true
  vi.stubGlobal('fetch', (path: string, init?: RequestInit) => {
    if (path !== '/api/session/events' || init?.method === 'POST' || !isFirstRead) return answerNow(path, init)
    isFirstRead = false
    return new Promise<Response>((resolve) => (sendLateAnswer = resolve))
  })
  openPage('/items/1')
  const strip = await screen.findByRole('region', { name: 'Phiên hiện tại' })
  expect(await within(strip).findByText('Laptop #1')).toBeInTheDocument()

  await act(async () => {
    sendLateAnswer(Response.json([]))
    await new Promise((resolve) => setTimeout(resolve, 20))
  })

  expect(within(strip).getByText('Laptop #1')).toBeInTheDocument()
})

test('phiên dài chỉ hiện các thao tác gần nhất', async () => {
  localStorage.setItem('personalization', 'granted')
  const { events } = startServer()
  for (let itemId = 1; itemId <= 30; itemId++) events.push({ item: makeItem(itemId), event: 'view' })
  openPage('/')

  const strip = await screen.findByRole('region', { name: 'Phiên hiện tại' })
  expect(await within(strip).findByText('Laptop #30')).toBeInTheDocument()
  expect(within(strip).getAllByRole('listitem')).toHaveLength(12)
  expect(within(strip).getByText(/18 thao tác trước đó/)).toBeInTheDocument()
})

test('mã sản phẩm không tồn tại thì báo rõ', async () => {
  stubServer({})
  openPage('/items/999')

  expect(await screen.findByText('Không có sản phẩm này.')).toBeInTheDocument()
})

test('máy chủ tắt thì báo lỗi thay vì trang trắng', async () => {
  vi.stubGlobal('fetch', () => Promise.reject(new TypeError('Failed to fetch')))
  openPage('/')

  expect(await screen.findByText('Không kết nối được máy chủ.')).toBeInTheDocument()
})
