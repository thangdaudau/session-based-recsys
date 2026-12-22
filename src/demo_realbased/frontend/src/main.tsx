import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router'
import './index.css'
import App from './App.tsx'

const container = document.getElementById('root')
if (container === null) throw new Error('index.html thiếu phần tử #root')

createRoot(container).render(
  <StrictMode>
    {/* Cập nhật URL và trang cùng lúc, để bộ lọc bấm liền sau danh mục không đọc phải URL cũ */}
    <BrowserRouter useTransitions={false}>
      <App />
    </BrowserRouter>
  </StrictMode>,
)
