// Kiểu dữ liệu khớp với backend/schemas.py
export type EventName = 'view' | 'addtocart' | 'transaction'
export type RecommendationSource = 'session' | 'content' | 'popular'

export interface Health {
  instance: string
  demo_now: number
}

export interface CategoryNode {
  category_id: number
  parent_id: number | null
  name: string
  item_count: number
  in_stock_count: number
  event_count: number
}

export interface Item {
  item_id: number
  name: string
  category_path: string[]
  category_id: number | null
  root_category_id: number | null
  available: boolean
  price: number | null
}

export interface ItemPage {
  items: Item[]
  total: number
}

export interface RecommendedItem {
  item: Item
  source: RecommendationSource
  explanation: string
  already_seen: boolean
}

export interface SessionEvent {
  item: Item
  event: EventName
}

export interface ReplayOverview {
  sessions: { session_id: number; event_count: number }[]
  hit_rate: number
  mean_reciprocal_rank: number
  prediction_count: number
  test_session_count: number
}

export interface ReplayStep {
  recommendations: RecommendedItem[]
  next_item: Item
  rank: number | null
}

export interface ReplaySession {
  items: Item[]
  steps: ReplayStep[]
  dropped_events: number
}

export class ApiError extends Error {
  readonly status: number

  constructor(status: number) {
    super(`Máy chủ trả mã ${status}`)
    this.status = status
  }
}

async function request(path: string, init?: RequestInit): Promise<Response> {
  const response = await fetch(`/api${path}`, init)
  if (!response.ok) throw new ApiError(response.status)
  return response
}

export async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await request(path, signal ? { signal } : undefined)
  return (await response.json()) as T
}

export async function startSession(): Promise<void> {
  await request('/session', { method: 'POST' })
}

export async function endSession(): Promise<void> {
  await request('/session', { method: 'DELETE' })
}

export async function postEvent(itemId: number, event: EventName): Promise<void> {
  await request('/session/events', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ item_id: itemId, event }),
  })
}

export function withQuery(path: string, parameters: Record<string, string | number | boolean | null>): string {
  const query = new URLSearchParams()
  for (const [name, value] of Object.entries(parameters)) {
    if (value !== null && value !== false) query.set(name, String(value))
  }
  const text = query.toString()
  return text ? `${path}?${text}` : path
}
