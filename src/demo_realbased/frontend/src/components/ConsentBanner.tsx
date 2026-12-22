import { useSession } from '../session/sessionContext.ts'

export function ConsentBanner() {
  const { consent, grantConsent, denyConsent } = useSession()
  if (consent !== 'unanswered') return null
  return (
    <aside className="consent" aria-label="Đồng ý cá nhân hoá">
      <p>
        Cho phép ghi lại các sản phẩm bạn bấm trong phiên này để gợi ý sản phẩm tiếp theo? Phiên tự xoá sau 30 phút không
        thao tác.
      </p>
      <button type="button" onClick={() => void grantConsent()}>
        Đồng ý
      </button>
      <button type="button" className="quiet" onClick={() => void denyConsent()}>
        Không
      </button>
    </aside>
  )
}
