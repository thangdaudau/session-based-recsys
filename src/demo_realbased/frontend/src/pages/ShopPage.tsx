import { Link, useSearchParams } from 'react-router'
import { withQuery, type CategoryNode, type ItemPage } from '../api.ts'
import { CategoryNavigation } from '../components/CategoryNavigation.tsx'
import { InStockToggle } from '../components/InStockToggle.tsx'
import { ItemCard } from '../components/ItemCard.tsx'
import { NextRecommendations } from '../components/NextRecommendations.tsx'
import { SessionStrip } from '../components/SessionStrip.tsx'
import { readCount, useInStockOnly } from '../filters.ts'
import { formatNumber } from '../format.ts'
import { useSession } from '../session/sessionContext.ts'
import { useApi } from '../useApi.ts'

const PAGE_SIZE = 24

export function ShopPage() {
  const [parameters] = useSearchParams()
  const [inStockOnly] = useInStockOnly()
  const { events } = useSession()
  const categoryId = parameters.has('category') ? Number(parameters.get('category')) : null
  const page = Math.max(1, readCount(parameters, 'page', 1))

  const categories = useApi<CategoryNode[]>('/categories')
  const items = useApi<ItemPage>(
    withQuery('/items', {
      category_id: categoryId,
      in_stock_only: inStockOnly,
      offset: (page - 1) * PAGE_SIZE,
      count: PAGE_SIZE,
    }),
  )
  const selected = categories.data?.find((category) => category.category_id === categoryId)
  const pageCount = Math.ceil((items.data?.total ?? 0) / PAGE_SIZE)

  const pageLink = (target: number) => {
    const query = new URLSearchParams(parameters)
    query.set('page', String(target))
    return `/?${query.toString()}`
  }

  return (
    <div className="shop">
      <CategoryNavigation categories={categories.data ?? []} selectedId={categoryId} inStockOnly={inStockOnly} />
      <div className="shop-main">
        <SessionStrip />
        {events.length > 0 && <NextRecommendations inStockOnly={inStockOnly} categoryId={categoryId} count={5} />}
        <section className="block" aria-label="Sản phẩm" aria-busy={items.isLoading}>
          <div className="block-heading">
            <h1>{selected?.name ?? 'Tất cả sản phẩm'}</h1>
            <InStockToggle />
          </div>
          {items.data && <p className="block-description">{formatNumber(items.data.total)} sản phẩm, xem nhiều nhất đứng trước</p>}
          {items.errorStatus === 0 && <p className="message">Không kết nối được máy chủ.</p>}
          {items.errorStatus !== null && items.errorStatus > 0 && <p className="message">Không có danh mục này.</p>}
          {items.data?.total === 0 && <p className="message">Không có sản phẩm nào còn hàng trong danh mục này.</p>}
          {items.data !== null && items.data.total > 0 && items.data.items.length === 0 && (
            <p className="message">Trang này không có sản phẩm nào.</p>
          )}
          <ul className="grid">
            {items.data?.items.map((item) => (
              <li key={item.item_id}>
                <ItemCard item={item} />
              </li>
            ))}
          </ul>
          {pageCount > 1 && (
            <nav className="pages" aria-label="Phân trang">
              {page > 1 && <Link to={pageLink(page - 1)}>Trang trước</Link>}
              <span>
                Trang {formatNumber(page)} / {formatNumber(pageCount)}
              </span>
              {page < pageCount && <Link to={pageLink(page + 1)}>Trang sau</Link>}
            </nav>
          )}
        </section>
      </div>
    </div>
  )
}
