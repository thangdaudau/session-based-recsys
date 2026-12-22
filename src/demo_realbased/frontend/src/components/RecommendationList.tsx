import type { RecommendationSource, RecommendedItem } from '../api.ts'
import { ItemCard } from './ItemCard.tsx'

const SOURCE_LABELS: Record<RecommendationSource, string> = {
  session: 'Theo phiên',
  content: 'Theo thuộc tính',
  popular: 'Phổ biến',
}

interface RecommendationListProps {
  recommendations: RecommendedItem[]
  showRank?: boolean
  highlightedItemId?: number
}

export function RecommendationList({ recommendations, showRank = false, highlightedItemId }: RecommendationListProps) {
  return (
    <ul className="grid">
      {recommendations.map((recommendation, index) => (
        <li key={recommendation.item.item_id}>
          <ItemCard
            item={recommendation.item}
            isHighlighted={recommendation.item.item_id === highlightedItemId}
            {...(showRank ? { badge: String(index + 1) } : {})}
          >
            <span className="explanation">
              <span className={`source source-${recommendation.source}`}>{SOURCE_LABELS[recommendation.source]}</span>
              {recommendation.explanation}
              {recommendation.already_seen && <em> · Đã xem</em>}
            </span>
          </ItemCard>
        </li>
      ))}
    </ul>
  )
}
