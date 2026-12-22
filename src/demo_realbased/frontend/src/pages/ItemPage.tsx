import { useEffect, useRef, useState } from 'react'
import { useLocation, useParams } from 'react-router'
import { withQuery, type EventName, type Item } from '../api.ts'
import { InStockToggle } from '../components/InStockToggle.tsx'
import { ItemPicture } from '../components/ItemPicture.tsx'
import { NextRecommendations } from '../components/NextRecommendations.tsx'
import { RecommendationBlock } from '../components/RecommendationBlock.tsx'
import { SessionStrip } from '../components/SessionStrip.tsx'
import { useInStockOnly } from '../filters.ts'
import { formatPrice } from '../format.ts'
import { useSession } from '../session/sessionContext.ts'
import { useApi } from '../useApi.ts'

/** Ghi một lượt xem cho mỗi lần mở trang; trả về true khi đã ghi xong. */
function useRecordedView(itemId: number): boolean {
  const { consent, record } = useSession()
  const { key: visitKey } = useLocation()
  const visit = `${visitKey}/${itemId}/${consent}`
  const startedVisit = useRef<string | null>(null)
  const [finishedVisit, setFinishedVisit] = useState<string | null>(null)

  useEffect(() => {
    // Effect có thể chạy hai lần cho cùng một lần mở trang (StrictMode)
    if (startedVisit.current === visit) return
    startedVisit.current = visit
    const finish = () => setFinishedVisit(visit)
    record(itemId, 'view').then(finish, finish)
  }, [itemId, record, visit])

  return finishedVisit === visit
}

export function ItemPage() {
  const itemId = Number(useParams().itemId)
  const [inStockOnly] = useInStockOnly()
  const { consent, record } = useSession()
  const { data: item, errorStatus } = useApi<Item>(`/items/${itemId}`)
  const isViewRecorded = useRecordedView(itemId)

  if (errorStatus !== null) {
    return <p className="message">{errorStatus === 0 ? 'Không kết nối được máy chủ.' : 'Không có sản phẩm này.'}</p>
  }
  if (item?.item_id !== itemId) return <p className="message">Đang tải…</p>

  const actions: { event: EventName; label: string }[] = [
    { event: 'addtocart', label: 'Thêm vào giỏ' },
    { event: 'transaction', label: 'Mua ngay' },
  ]
  return (
    <>
      <SessionStrip />
      <article className="detail">
        <ItemPicture rootCategoryId={item.root_category_id} />
        <div>
          <p className="path">{item.category_path.join(' › ') || 'Không có thông tin danh mục'}</p>
          <h1>{item.name}</h1>
          <p className="detail-price">
            {formatPrice(item.price)} {item.price !== null && <small>(đơn vị ẩn)</small>}
          </p>
          <p className={item.available ? 'in-stock' : 'out-of-stock'}>{item.available ? 'Còn hàng' : 'Hết hàng'}</p>
          <div className="actions">
            {actions.map(({ event, label }) => (
              <button
                key={event}
                type="button"
                className={event === 'transaction' ? 'secondary' : ''}
                disabled={!item.available || consent !== 'granted'}
                onClick={() => void record(itemId, event)}
              >
                {label}
              </button>
            ))}
          </div>
          {consent !== 'granted' && <p className="hint">Bật cá nhân hoá để thao tác được ghi vào phiên.</p>}
        </div>
      </article>
      <div className="filter-row">
        <InStockToggle />
      </div>
      <NextRecommendations inStockOnly={inStockOnly} currentItemId={itemId} count={12} isReady={isViewRecorded} />
      <RecommendationBlock
        title="Sản phẩm có thuộc tính tương đương"
        description="So theo thuộc tính của sản phẩm đang xem, không dùng hành vi của khách."
        emptyMessage="Không có sản phẩm nào đủ giống về thuộc tính và thoả bộ lọc."
        path={withQuery(`/items/${itemId}/similar`, { in_stock_only: inStockOnly, count: 6 })}
      />
    </>
  )
}
