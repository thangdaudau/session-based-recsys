import { useInStockOnly } from '../filters.ts'

export function InStockToggle() {
  const [inStockOnly, setInStockOnly] = useInStockOnly()
  return (
    <label className="toggle">
      <input type="checkbox" checked={inStockOnly} onChange={(event) => setInStockOnly(event.target.checked)} />
      Chỉ hàng còn
    </label>
  )
}
