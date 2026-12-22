import { render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import App from './App.tsx'

test('báo đã kết nối khi máy chủ trả lời', async () => {
  const fetchMock = vi.fn(() => Promise.resolve(Response.json({ status: 'ok' })))
  vi.stubGlobal('fetch', fetchMock)

  render(<App />)

  expect(await screen.findByText('Đã kết nối máy chủ')).toBeInTheDocument()
  expect(fetchMock).toHaveBeenCalledWith('/api/health')
})

test('báo lỗi khi không gọi được máy chủ', async () => {
  vi.stubGlobal('fetch', vi.fn(() => Promise.reject(new TypeError('Failed to fetch'))))

  render(<App />)

  expect(await screen.findByText('Không kết nối được máy chủ')).toBeInTheDocument()
})

test('báo lỗi khi máy chủ trả mã lỗi', async () => {
  vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(new Response(null, { status: 502 }))))

  render(<App />)

  expect(await screen.findByText('Không kết nối được máy chủ')).toBeInTheDocument()
})
