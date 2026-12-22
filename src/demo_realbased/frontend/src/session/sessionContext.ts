import { createContext, use } from 'react'
import type { EventName, SessionEvent } from '../api.ts'

export type Consent = 'granted' | 'denied' | 'unanswered'

export interface SessionState {
  consent: Consent
  events: SessionEvent[]
  /** Tăng mỗi khi phiên đổi, để các khối gợi ý biết lúc cần tải lại. */
  version: number
  /** Thao tác gần nhất không ghi được vì máy chủ không trả lời. */
  hasFailed: boolean
  grantConsent: () => Promise<void>
  denyConsent: () => Promise<void>
  restart: () => Promise<void>
  record: (itemId: number, event: EventName) => Promise<void>
}

export const SessionContext = createContext<SessionState | null>(null)

export function useSession(): SessionState {
  const session = use(SessionContext)
  if (session === null) throw new Error('useSession phải nằm trong SessionProvider')
  return session
}
