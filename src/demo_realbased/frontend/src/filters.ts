import { useSearchParams } from 'react-router'

const IN_STOCK_PARAMETER = 'in_stock'

/** Bộ lọc "chỉ hàng còn" nằm trên URL để giữ nguyên khi chuyển giữa các trang. */
export function useInStockOnly(): [boolean, (value: boolean) => void] {
  const [parameters, setParameters] = useSearchParams()
  const setInStockOnly = (value: boolean) => {
    setParameters((current) => {
      if (value) current.set(IN_STOCK_PARAMETER, '1')
      else current.delete(IN_STOCK_PARAMETER)
      current.delete('page')
      return current
    })
  }
  return [parameters.has(IN_STOCK_PARAMETER), setInStockOnly]
}

export function itemLink(itemId: number, inStockOnly: boolean): string {
  return `/items/${itemId}${inStockOnly ? `?${IN_STOCK_PARAMETER}=1` : ''}`
}

export function categoryLink(categoryId: number | null, inStockOnly: boolean): string {
  const query = new URLSearchParams()
  if (categoryId !== null) query.set('category', String(categoryId))
  if (inStockOnly) query.set(IN_STOCK_PARAMETER, '1')
  const text = query.toString()
  return text ? `/?${text}` : '/'
}

/** Số nguyên không âm trên URL; thiếu hoặc không hợp lệ thì lấy giá trị mặc định. */
export function readCount(parameters: URLSearchParams, name: string, fallback: number): number {
  const text = parameters.get(name) ?? ''
  return /^\d+$/.test(text) ? Number(text) : fallback
}
