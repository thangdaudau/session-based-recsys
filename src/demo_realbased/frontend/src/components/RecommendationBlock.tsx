import type { RecommendedItem } from '../api.ts'
import { useApi } from '../useApi.ts'
import { RecommendationList } from './RecommendationList.tsx'

interface RecommendationBlockProps {
  title: string
  description: string
  emptyMessage: string
  /** null: chưa đủ điều kiện để tải. */
  path: string | null
  version?: number
}

export function RecommendationBlock({ title, description, emptyMessage, path, version = 0 }: RecommendationBlockProps) {
  const { data, isLoading, errorStatus } = useApi<RecommendedItem[]>(path, version)
  return (
    <section className="block" aria-label={title} aria-busy={isLoading}>
      <h2>{title}</h2>
      <p className="block-description">{description}</p>
      {errorStatus !== null && <p className="message">Không tải được gợi ý. Máy chủ có đang chạy không?</p>}
      {data === null && isLoading && <p className="message">Đang tải…</p>}
      {data?.length === 0 && <p className="message">{emptyMessage}</p>}
      {data !== null && data.length > 0 && <RecommendationList recommendations={data} />}
    </section>
  )
}
