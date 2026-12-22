import { expect, test, type APIRequestContext } from '@playwright/test'

test.skip(process.env.E2E_BASE_URL === undefined, 'Chỉ có nhiều backend khi chạy qua Docker Compose')

async function servedBy(request: APIRequestContext, path: string): Promise<string> {
  const response = await request.get(path)
  expect(response.ok()).toBe(true)
  return response.headers()['x-served-by'] ?? ''
}

test('mỗi phiên luôn vào một backend, các phiên chia cho cả hai backend', async ({ playwright, baseURL }) => {
  const backendsInUse = new Set<string>()
  for (let index = 0; index < 20; index++) {
    const visitor = await playwright.request.newContext({ baseURL: baseURL ?? '' })
    await visitor.post('/api/session')
    const backendsOfSession = new Set<string>()
    for (let repeat = 0; repeat < 10; repeat++) {
      await visitor.post('/api/session/events', { data: { item_id: 461686, event: 'view' } })
      backendsOfSession.add(await servedBy(visitor, '/api/session/recommendations'))
    }
    const events = (await (await visitor.get('/api/session/events')).json()) as unknown[]
    expect(backendsOfSession.size).toBe(1)
    expect(events).toHaveLength(10)
    backendsOfSession.forEach((backend) => backendsInUse.add(backend))
    await visitor.dispose()
  }
  expect([...backendsInUse].sort()).toEqual(['backend-1', 'backend-2'])
})
