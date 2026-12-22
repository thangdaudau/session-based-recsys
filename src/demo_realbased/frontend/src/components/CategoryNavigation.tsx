import { ChevronLeft } from 'lucide-react'
import { Link } from 'react-router'
import type { CategoryNode } from '../api.ts'
import { categoryLink } from '../filters.ts'
import { formatNumber } from '../format.ts'

interface CategoryNavigationProps {
  categories: CategoryNode[]
  selectedId: number | null
  inStockOnly: boolean
}

/** Hiện các danh mục con của danh mục đang chọn; danh mục không có con thì hiện các danh mục cùng cấp. */
export function CategoryNavigation({ categories, selectedId, inStockOnly }: CategoryNavigationProps) {
  const selected = categories.find((category) => category.category_id === selectedId)
  const hasChildren = categories.some((category) => category.parent_id === selectedId)
  const listParentId = hasChildren ? selectedId : (selected?.parent_id ?? null)
  const listParent = categories.find((category) => category.category_id === listParentId)
  const listed = categories.filter((category) => category.parent_id === listParentId)
  return (
    <nav className="categories" aria-label="Danh mục">
      <h2>{listParent?.name ?? 'Danh mục'}</h2>
      {listParent && (
        <Link className="back" to={categoryLink(listParent.parent_id, inStockOnly)}>
          <ChevronLeft size={14} aria-hidden="true" /> Lên một cấp
        </Link>
      )}
      <ul>
        {listed.map((category) => (
          <li key={category.category_id}>
            <Link
              to={categoryLink(category.category_id, inStockOnly)}
              aria-current={category.category_id === selectedId ? 'page' : undefined}
            >
              <span>{category.name}</span>{' '}
              <span className="count">{formatNumber(inStockOnly ? category.in_stock_count : category.item_count)}</span>
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  )
}
