import { useEffect, useRef } from 'react'
import { NavLink, Outlet, Route, Routes, useLocation, useNavigationType, useSearchParams } from 'react-router'
import type { Health } from './api.ts'
import { ConsentBanner } from './components/ConsentBanner.tsx'
import { formatDate } from './format.ts'
import { ItemPage } from './pages/ItemPage.tsx'
import { ReplayPage } from './pages/ReplayPage.tsx'
import { ShopPage } from './pages/ShopPage.tsx'
import { SessionProvider } from './session/SessionProvider.tsx'
import { useSession } from './session/sessionContext.ts'
import { useApi } from './useApi.ts'

function PersonalizationToggle() {
  const { consent, grantConsent, denyConsent } = useSession()
  const isGranted = consent === 'granted'
  return (
    <label className="toggle">
      <input type="checkbox" checked={isGranted} onChange={() => void (isGranted ? denyConsent() : grantConsent())} />
      Cá nhân hoá
    </label>
  )
}

/** Mở trang, danh mục hoặc sản phẩm khác thì về đầu trang; nút Back của trình duyệt thì để trình duyệt lo. */
function useScrollToTop() {
  const { pathname } = useLocation()
  const [parameters] = useSearchParams()
  const navigationType = useNavigationType()
  const place = [pathname, parameters.get('category'), parameters.get('page')].join('|')
  const previousPlace = useRef(place)

  useEffect(() => {
    if (previousPlace.current === place) return
    previousPlace.current = place
    if (navigationType !== 'POP') window.scrollTo(0, 0)
  }, [place, navigationType])
}

function Layout() {
  useScrollToTop()
  const { data: health } = useApi<Health>('/health')
  const { hasFailed } = useSession()
  return (
    <>
      <header className="header">
        <span className="brand">Gợi ý theo phiên</span>
        <nav aria-label="Trang">
          <NavLink to="/">Cửa hàng</NavLink>
          <NavLink to="/replay">Phát lại phiên thật</NavLink>
        </nav>
        <PersonalizationToggle />
      </header>
      <aside className="notice" aria-label="Lưu ý về dữ liệu">
        Tên sản phẩm là <strong>giả lập</strong> theo danh mục vì dữ liệu RetailRocket đã mã hoá tên. Giá suy ra từ một thuộc tính
        số của dữ liệu, không rõ đơn vị tiền.
        {health && ` Dữ liệu tính đến hết ngày ${formatDate(health.demo_now - 1)}.`}
      </aside>
      {hasFailed && (
        <p className="failure" role="alert">
          Không kết nối được máy chủ, thao tác vừa rồi chưa được ghi. Hãy thử lại.
        </p>
      )}
      <main>
        <Outlet />
      </main>
      <ConsentBanner />
    </>
  )
}

export default function App() {
  return (
    <SessionProvider>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<ShopPage />} />
          <Route path="items/:itemId" element={<ItemPage />} />
          <Route path="replay" element={<ReplayPage />} />
          <Route path="*" element={<p className="message">Không có trang này.</p>} />
        </Route>
      </Routes>
    </SessionProvider>
  )
}
