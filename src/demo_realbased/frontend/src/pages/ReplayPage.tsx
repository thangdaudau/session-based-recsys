import { useEffect, useRef } from 'react'
import { useSearchParams } from 'react-router'
import type { Item, ReplayOverview, ReplaySession } from '../api.ts'
import { ItemPicture } from '../components/ItemPicture.tsx'
import { RecommendationList } from '../components/RecommendationList.tsx'
import { readCount } from '../filters.ts'
import { formatDecimal, formatNumber, formatPercent } from '../format.ts'
import { useApi } from '../useApi.ts'

export function ReplayPage() {
  const [parameters, setParameters] = useSearchParams()
  const { data: overview, errorStatus } = useApi<ReplayOverview>('/replay')
  const requestedId = parameters.get('session')
  const sessionId = requestedId === null ? overview?.sessions[0]?.session_id : Number(requestedId)

  const openSession = (id: number) => setParameters({ session: String(id) })

  if (errorStatus !== null) return <p className="message">Không tải được dữ liệu phát lại.</p>
  if (overview === null || sessionId === undefined) return <p className="message">Đang tải…</p>

  const position = overview.sessions.findIndex((session) => session.session_id === sessionId)
  const followingSession = overview.sessions[(position + 1) % overview.sessions.length]
  return (
    <>
      <section className="replay-intro">
        <h1>Phát lại phiên thật</h1>
        <p>
          Đây là phiên của khách thật trong 7 ngày sau mốc dữ liệu, mô hình chưa từng thấy. Ở mỗi bước, mô hình chỉ biết các
          sản phẩm khách đã xem và đưa ra 20 gợi ý; trang đối chiếu với sản phẩm khách xem tiếp.
        </p>
        <dl className="metrics">
          <div>
            <dt>{formatPercent(overview.hit_rate)}</dt>
            <dd>
              số lần dự đoán có sản phẩm khách xem tiếp nằm trong 20 gợi ý (HitRate@20), tính trên{' '}
              {formatNumber(overview.prediction_count)} lần dự đoán của {formatNumber(overview.test_session_count)} phiên
            </dd>
          </div>
          <div>
            <dt>{formatDecimal(overview.mean_reciprocal_rank)}</dt>
            <dd>trung bình của 1/thứ hạng, trượt tính là 0 (MRR@20); trúng ngay vị trí đầu là 1</dd>
          </div>
        </dl>
      </section>
      <div className="replay-picker">
        <label>
          Phiên{' '}
          <select value={sessionId} onChange={(event) => openSession(Number(event.target.value))}>
            {position === -1 && <option value={sessionId}>#{sessionId}</option>}
            {overview.sessions.map((session) => (
              <option key={session.session_id} value={session.session_id}>
                #{session.session_id} · {session.event_count} thao tác
              </option>
            ))}
          </select>
        </label>
        {followingSession && (
          <button type="button" className="secondary" onClick={() => openSession(followingSession.session_id)}>
            Phiên khác
          </button>
        )}
        <span className="hint">{formatNumber(overview.sessions.length)} phiên được chọn ngẫu nhiên, không chọn theo kết quả.</span>
      </div>
      <ReplayPlayer key={sessionId} sessionId={sessionId} />
    </>
  )
}

function ReplayPlayer({ sessionId }: { sessionId: number }) {
  const [parameters, setParameters] = useSearchParams()
  const { data: session, errorStatus } = useApi<ReplaySession>(`/replay/${sessionId}`)

  if (errorStatus !== null) return <p className="message">Không có phiên này trong tập test.</p>
  if (session === null) return <p className="message">Đang tải…</p>

  const lastStep = session.steps.length - 1
  const stepIndex = Math.min(readCount(parameters, 'step', 0), lastStep)
  const step = session.steps[stepIndex]
  if (step === undefined) return null
  const goTo = (index: number) => setParameters({ session: String(sessionId), step: String(index) }, { replace: true })
  const isRepeat = session.items.slice(0, stepIndex + 1).some((item) => item.item_id === step.next_item.item_id)
  const hits = session.steps.filter(({ rank }) => rank !== null).length

  return (
    <section aria-label="Diễn biến phiên">
      <Timeline items={session.items} stepIndex={stepIndex} />
      {session.dropped_events > 0 && (
        <p className="hint">
          Đã bỏ {session.dropped_events} thao tác trên sản phẩm chưa từng xuất hiện trong dữ liệu huấn luyện, giống lúc đánh giá.
        </p>
      )}
      <div className="player">
        <button type="button" className="secondary" disabled={stepIndex === 0} onClick={() => goTo(stepIndex - 1)}>
          Bước trước
        </button>
        <span>
          Bước {stepIndex + 1} / {session.steps.length}
        </span>
        <button type="button" disabled={stepIndex === lastStep} onClick={() => goTo(stepIndex + 1)}>
          Bước tiếp
        </button>
        <span className="hint">
          Cả phiên trúng {hits}/{session.steps.length} lần
        </span>
      </div>
      <p className={step.rank === null ? 'verdict verdict-miss' : 'verdict verdict-hit'} role="status">
        Khách xem tiếp <strong>{step.next_item.name}</strong>
        {isRepeat && ' (đã xem trước đó trong phiên)'}:{' '}
        {step.rank === null ? 'trượt, không có trong 20 gợi ý.' : `trúng, đứng thứ ${step.rank} trong 20 gợi ý.`}
      </p>
      {step.recommendations.length === 0 ? (
        <p className="message">Mô hình không tìm được phiên tương tự nào ở bước này.</p>
      ) : (
        <RecommendationList recommendations={step.recommendations} showRank highlightedItemId={step.next_item.item_id} />
      )}
    </section>
  )
}

/** Các sản phẩm của phiên theo thứ tự xem; tự cuộn ngang để ô khách xem tiếp nằm giữa dải. */
function Timeline({ items, stepIndex }: { items: Item[]; stepIndex: number }) {
  const list = useRef<HTMLOListElement>(null)
  const nextItem = useRef<HTMLLIElement>(null)

  useEffect(() => {
    if (list.current === null || nextItem.current === null) return
    const { offsetLeft, offsetWidth } = nextItem.current
    list.current.scrollLeft = offsetLeft - (list.current.clientWidth - offsetWidth) / 2
  }, [stepIndex])

  return (
    <ol className="timeline" ref={list}>
      {items.map((item, index) => {
        const state = index <= stepIndex ? 'seen' : index === stepIndex + 1 ? 'next' : 'later'
        return (
          <li key={index} className={`timeline-${state}`} ref={state === 'next' ? nextItem : null}>
            <ItemPicture rootCategoryId={item.root_category_id} />
            <span>{state === 'later' ? '?' : item.name}</span>
          </li>
        )
      })}
    </ol>
  )
}
