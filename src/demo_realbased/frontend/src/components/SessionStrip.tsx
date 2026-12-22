import { CreditCard, Eye, ShoppingCart } from 'lucide-react'
import { Link } from 'react-router'
import type { EventName } from '../api.ts'
import { itemLink, useInStockOnly } from '../filters.ts'
import { useSession } from '../session/sessionContext.ts'

const EVENTS: Record<EventName, { label: string; icon: typeof Eye }> = {
  view: { label: 'Xem', icon: Eye },
  addtocart: { label: 'Thêm vào giỏ', icon: ShoppingCart },
  transaction: { label: 'Mua', icon: CreditCard },
}

const SHOWN_EVENTS = 12

export function SessionStrip() {
  const { consent, events, restart } = useSession()
  const [inStockOnly] = useInStockOnly()
  if (consent !== 'granted') return null
  const hiddenCount = Math.max(0, events.length - SHOWN_EVENTS)
  return (
    <section className="strip" aria-label="Phiên hiện tại">
      <h2>Phiên của bạn</h2>
      {events.length === 0 ? (
        <p>Chưa có thao tác nào. Bấm vào một sản phẩm để bắt đầu.</p>
      ) : (
        <>
          {hiddenCount > 0 && <p>… và {hiddenCount} thao tác trước đó</p>}
          <ol>
            {events.slice(hiddenCount).map(({ item, event }, index) => {
              const { label, icon: Icon } = EVENTS[event]
              return (
                <li key={hiddenCount + index}>
                  <Link to={itemLink(item.item_id, inStockOnly)} className={`step step-${event}`}>
                    <Icon size={14} aria-label={label} />
                    {item.name}
                  </Link>
                </li>
              )
            })}
          </ol>
          <button type="button" className="quiet" onClick={() => void restart()}>
            Bắt đầu phiên mới
          </button>
        </>
      )}
    </section>
  )
}
