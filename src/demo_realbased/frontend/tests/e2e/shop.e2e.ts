import { expect, test, type Page } from '@playwright/test'

const NEXT_BLOCK = 'Gợi ý tiếp theo trong phiên của bạn'
const SIMILAR_BLOCK = 'Sản phẩm có thuộc tính tương đương'

const block = (page: Page, name: string) => page.getByRole('region', { name, exact: true })

/** Tên các sản phẩm trong một khối, sau khi khối tải xong. */
async function itemNames(page: Page, blockName: string): Promise<string[]> {
  await expect(block(page, blockName)).toHaveAttribute('aria-busy', 'false')
  await expect(block(page, blockName).locator('.card').first()).toBeVisible()
  return block(page, blockName).locator('.card-name').allTextContents()
}

async function openAndAgree(page: Page, path: string): Promise<void> {
  await page.goto(path)
  await page.getByRole('button', { name: 'Đồng ý' }).click()
  await expect(page.getByRole('region', { name: 'Phiên hiện tại' })).toBeVisible()
}

test('tình huống 1: chọn nhánh danh mục và chỉ hàng còn', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: /^Điện tử/ }).click()
  await page.getByRole('link', { name: /^Máy tính / }).click()
  await page.getByRole('checkbox', { name: 'Chỉ hàng còn' }).check()

  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Máy tính')
  await expect(page).toHaveURL(/category=384.*in_stock=1/)
  expect((await itemNames(page, 'Sản phẩm')).length).toBe(24)
  await expect(block(page, 'Sản phẩm').getByText('Hết hàng')).toHaveCount(0)
})

test('máy chậm: bật bộ lọc ngay sau khi chọn danh mục không làm mất danh mục', async ({ page, context }) => {
  const browserSession = await context.newCDPSession(page)
  await browserSession.send('Emulation.setCPUThrottlingRate', { rate: 6 })
  await page.goto('/')
  await page.getByRole('link', { name: /^Điện tử/ }).click()
  await page.getByRole('link', { name: /^Máy tính / }).click()
  await page.getByRole('checkbox', { name: 'Chỉ hàng còn' }).click()

  await expect(page).toHaveURL(/category=384.*in_stock=1/)
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Máy tính')
})

test('sang trang hoặc đổi danh mục thì về đầu trang, bật bộ lọc thì giữ nguyên chỗ đang xem', async ({ page }) => {
  const scrollTop = () => page.evaluate(() => Math.round(window.scrollY))
  const scrollTo = (top: number) => page.evaluate((target) => window.scrollTo(0, target), top)
  await page.goto('/')
  await itemNames(page, 'Sản phẩm')

  await page.getByRole('link', { name: 'Trang sau' }).click()
  await expect(page.getByText(/^Trang 2 \//)).toBeVisible()
  await expect.poll(scrollTop).toBe(0)

  await scrollTo(300)
  await page.getByRole('link', { name: /^Thời trang/ }).click()
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Thời trang')
  await expect.poll(scrollTop).toBe(0)

  await scrollTo(300)
  await page.getByRole('checkbox', { name: 'Chỉ hàng còn' }).evaluate((toggle: HTMLInputElement) => toggle.click())
  await expect(page).toHaveURL(/in_stock=1/)
  await itemNames(page, 'Sản phẩm')
  expect(await scrollTop()).toBe(300)
})

test('tình huống 2: gợi ý đổi theo từng thao tác trong phiên', async ({ page }) => {
  await openAndAgree(page, '/')
  await block(page, 'Sản phẩm').locator('.card', { hasNotText: 'Hết hàng' }).first().click()
  const strip = page.getByRole('region', { name: 'Phiên hiện tại' })
  await expect(strip.getByRole('listitem')).toHaveCount(1)
  const afterFirstView = await itemNames(page, NEXT_BLOCK)
  await expect(block(page, NEXT_BLOCK).getByText(/\d+\/\d+ phiên tương tự có sản phẩm này/).first()).toBeVisible()

  await block(page, NEXT_BLOCK).locator('.card', { hasNotText: 'Hết hàng' }).first().click()
  await expect(strip.getByRole('listitem')).toHaveCount(2)
  const afterSecondView = await itemNames(page, NEXT_BLOCK)
  expect(afterSecondView).not.toEqual(afterFirstView)

  await page.getByRole('button', { name: 'Thêm vào giỏ' }).click()
  await expect(strip.getByRole('listitem')).toHaveCount(3)
  await expect(strip.getByLabel('Thêm vào giỏ')).toHaveCount(1)

  await page.reload()
  await expect(strip.getByRole('listitem')).toHaveCount(4)
})

test('tình huống 3: so sánh sản phẩm tương đương kèm giải thích', async ({ page }) => {
  await openAndAgree(page, '/')
  await block(page, 'Sản phẩm').locator('.card').nth(2).click()
  const viewedName = (await page.getByRole('heading', { level: 1 }).textContent()) ?? ''

  const similarNames = await itemNames(page, SIMILAR_BLOCK)

  expect(similarNames).not.toContain(viewedName)
  await expect(block(page, SIMILAR_BLOCK).getByText(/[Tt]rùng \d+\/\d+ thuộc tính với/)).toHaveCount(similarNames.length)
  expect(await itemNames(page, NEXT_BLOCK)).not.toContain(viewedName)
})

test('item lạnh: content-based bọc lót khi không có phiên tương tự', async ({ page, request }) => {
  const total = ((await (await request.get('/api/items?in_stock_only=true&count=1')).json()) as { total: number }).total
  const lastPage = (await (await request.get(`/api/items?in_stock_only=true&offset=${total - 1}&count=1`)).json()) as {
    items: { item_id: number }[]
  }
  const coldItemId = lastPage.items[0]?.item_id
  await openAndAgree(page, `/items/${coldItemId}`)

  await itemNames(page, NEXT_BLOCK)

  await expect(block(page, NEXT_BLOCK).getByText('Theo thuộc tính').first()).toBeVisible()
  await expect(block(page, NEXT_BLOCK).getByText('Theo phiên')).toHaveCount(0)
})

test('không đồng ý cá nhân hoá thì không có phiên, chỉ có hàng phổ biến', async ({ page, context }) => {
  await page.goto('/')
  await page.getByRole('button', { name: 'Không', exact: true }).click()
  await block(page, 'Sản phẩm').locator('.card').first().click()

  await itemNames(page, NEXT_BLOCK)

  await expect(block(page, NEXT_BLOCK).getByText('Theo phiên')).toHaveCount(0)
  await expect(block(page, NEXT_BLOCK).getByText('Phổ biến').first()).toBeVisible()
  expect((await context.cookies()).map((cookie) => cookie.name)).not.toContain('session_id')
})

test('mở lại trình duyệt: cookie phiên đã mất thì tự có phiên mới, không hỏi lại', async ({ page, context }) => {
  await openAndAgree(page, '/items/461686')
  const strip = page.getByRole('region', { name: 'Phiên hiện tại' })
  await expect(strip.getByRole('listitem')).toHaveCount(1)
  await context.clearCookies()

  await page.goto('/items/219512')

  await expect(strip.getByRole('listitem')).toHaveCount(1)
  await expect(strip.getByRole('listitem')).toContainText('#219512')
  await expect(page.getByRole('button', { name: 'Đồng ý' })).toHaveCount(0)
  await expect(page.getByRole('alert')).toHaveCount(0)
})

test('phiên hết hạn khi trang đang mở: thao tác kế tiếp mở đầu phiên mới', async ({ page }) => {
  await openAndAgree(page, '/items/461686')
  const strip = page.getByRole('region', { name: 'Phiên hiện tại' })
  await expect(strip.getByRole('listitem')).toHaveCount(1)
  // Máy chủ xoá trạng thái phiên còn cookie giữ nguyên, giống lúc quá 30 phút không thao tác
  const cookie = (await page.context().cookies()).find(({ name }) => name === 'session_id')
  await page.request.delete('/api/session')
  if (cookie !== undefined) await page.context().addCookies([cookie])

  await page.getByRole('button', { name: 'Thêm vào giỏ' }).click()

  await expect(strip.getByLabel('Thêm vào giỏ')).toHaveCount(1)
  await expect(strip.getByRole('listitem')).toHaveCount(1)
  await itemNames(page, NEXT_BLOCK)
})

test('phát lại phiên thật và đi hết các bước', async ({ page }) => {
  await page.goto('/replay')
  await expect(page.getByText('55,8%')).toBeVisible()
  const nextStep = page.getByRole('button', { name: 'Bước tiếp' })
  const player = page.getByRole('region', { name: 'Diễn biến phiên' })

  const picker = page.getByRole('combobox')
  const firstSession = await picker.inputValue()
  await page.getByRole('button', { name: 'Phiên khác' }).click()
  await expect(picker).not.toHaveValue(firstSession)
  await expect(player.getByRole('status')).toContainText('Khách xem tiếp')
  const stepCount = Number((await player.getByText(/^Bước 1 \/ \d+$/).textContent())?.split('/')[1])
  for (let step = 2; step <= stepCount; step++) {
    await nextStep.click()
    await expect(player.getByText(`Bước ${step} / ${stepCount}`)).toBeVisible()
  }
  await expect(nextStep).toBeDisabled()

  const isHit = (await player.getByRole('status').textContent())?.includes('trúng')
  await expect(player.locator('.card-highlighted')).toHaveCount(isHit ? 1 : 0)
})

test('phát lại phiên dài: dải thao tác cuộn theo bước đang xem, trang không bị giật', async ({ page }) => {
  await page.goto('/replay?session=1244944&step=20')
  // Khung hỏi đồng ý che nút thì Playwright sẽ tự cuộn trang để bấm
  await page.getByRole('button', { name: 'Không', exact: true }).click()
  const player = page.getByRole('region', { name: 'Diễn biến phiên' })
  const nextItem = player.locator('.timeline-next')
  await expect(nextItem).toBeInViewport({ ratio: 0.9 })

  await player.getByRole('button', { name: 'Bước tiếp' }).scrollIntoViewIfNeeded()
  const pagePosition = await page.evaluate(() => window.scrollY)
  for (let step = 22; step <= 30; step++) {
    await player.getByRole('button', { name: 'Bước tiếp' }).click()
    await expect(player.getByText(`Bước ${step} / 49`)).toBeVisible()
  }

  await expect(nextItem).toBeInViewport({ ratio: 0.5 })
  expect(await page.evaluate(() => window.scrollY)).toBe(pagePosition)
})
