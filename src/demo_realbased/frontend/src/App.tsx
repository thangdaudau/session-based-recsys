import { useEffect, useState } from 'react'

type ConnectionStatus = 'checking' | 'connected' | 'failed'

const STATUS_MESSAGES: Record<ConnectionStatus, string> = {
  checking: 'Đang kết nối máy chủ…',
  connected: 'Đã kết nối máy chủ',
  failed: 'Không kết nối được máy chủ',
}

async function isBackendHealthy(): Promise<boolean> {
  try {
    const response = await fetch('/api/health')
    return response.ok
  } catch {
    return false
  }
}

export default function App() {
  const [status, setStatus] = useState<ConnectionStatus>('checking')

  useEffect(() => {
    void isBackendHealthy().then((healthy) => setStatus(healthy ? 'connected' : 'failed'))
  }, [])

  return (
    <main>
      <h1>Demo gợi ý theo phiên</h1>
      <p role="status">{STATUS_MESSAGES[status]}</p>
    </main>
  )
}
