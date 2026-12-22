import type { ReactNode } from 'react'
import { Link } from 'react-router'
import type { Item } from '../api.ts'
import { itemLink, useInStockOnly } from '../filters.ts'
import { formatPrice } from '../format.ts'
import { ItemPicture } from './ItemPicture.tsx'

interface ItemCardProps {
  item: Item
  /** Nhãn góc trên, ví dụ thứ hạng. */
  badge?: string
  isHighlighted?: boolean
  children?: ReactNode
}

export function ItemCard({ item, badge, isHighlighted = false, children }: ItemCardProps) {
  const [inStockOnly] = useInStockOnly()
  return (
    <Link className={isHighlighted ? 'card card-highlighted' : 'card'} to={itemLink(item.item_id, inStockOnly)}>
      {badge !== undefined && <span className="card-badge">{badge}</span>}
      <ItemPicture rootCategoryId={item.root_category_id} />
      <span className="card-name">{item.name}</span>
      <span className="card-facts">
        <span className="price">{formatPrice(item.price)}</span>
        {!item.available && <span className="out-of-stock">Hết hàng</span>}
      </span>
      {children}
    </Link>
  )
}
