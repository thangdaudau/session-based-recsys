import { vi } from 'vitest'
import type { Item, RecommendedItem } from './api.ts'

export function makeItem(itemId: number, overrides: Partial<Item> = {}): Item {
  return {
    item_id: itemId,
    name: `Laptop #${itemId}`,
    category_path: ['Điện tử', 'Laptop'],
    category_id: 1051,
    root_category_id: 140,
    available: true,
    price: 1234,
    ...overrides,
  }
}

export function makeRecommendation(itemId: number, overrides: Partial<RecommendedItem> = {}): RecommendedItem {
  return {
    item: makeItem(itemId),
    source: 'session',
    explanation: '40/100 phiên tương tự có sản phẩm này',
    already_seen: false,
    ...overrides,
  }
}

type Answer = (url: URL, init: RequestInit) => unknown

/** Thay fetch bằng bảng trả lời theo "METHOD /đường-dẫn"; trả về danh sách lời gọi đã nhận. */
export function stubServer(answers: Record<string, Answer>): string[] {
  const calls: string[] = []
  vi.stubGlobal('fetch', (path: string, init: RequestInit = {}) => {
    const url = new URL(path, 'http://demo.test')
    const method = init.method ?? 'GET'
    calls.push(`${method} ${path}`)
    const answer = answers[`${method} ${url.pathname}`]
    if (answer === undefined) return Promise.resolve(new Response(null, { status: 404 }))
    const body = answer(url, init)
    if (body instanceof Response) return Promise.resolve(body)
    return Promise.resolve(body === undefined ? new Response(null, { status: 204 }) : Response.json(body))
  })
  return calls
}
