import { withQuery } from '../api.ts'
import { useSession } from '../session/sessionContext.ts'
import { RecommendationBlock } from './RecommendationBlock.tsx'

interface NextRecommendationsProps {
  inStockOnly: boolean
  categoryId?: number | null
  currentItemId?: number | null
  count: number
  /** Trang chi tiết chờ ghi xong lượt xem rồi mới lấy gợi ý. */
  isReady?: boolean
}

export function NextRecommendations(props: NextRecommendationsProps) {
  const { inStockOnly, categoryId = null, currentItemId = null, count, isReady = true } = props
  const { events, version } = useSession()
  const path = withQuery('/session/recommendations', {
    current_item: currentItemId,
    category_id: categoryId,
    in_stock_only: inStockOnly,
    count,
  })
  return (
    <RecommendationBlock
      title="Gợi ý tiếp theo trong phiên của bạn"
      description={
        events.length > 0
          ? 'Tính từ các thao tác trong phiên hiện tại, đổi sau mỗi lần bạn bấm.'
          : 'Phiên chưa có thao tác nào nên đây là các sản phẩm được xem nhiều.'
      }
      emptyMessage="Không có sản phẩm nào phù hợp với phiên và bộ lọc hiện tại."
      path={isReady ? path : null}
      version={version}
    />
  )
}
