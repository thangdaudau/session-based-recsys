import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { ApiError, endSession, getJson, postEvent, startSession, type EventName, type SessionEvent } from '../api.ts'
import { SessionContext, type Consent, type SessionState } from './sessionContext.ts'

const CONSENT_KEY = 'personalization'

function readConsent(): Consent {
  const saved = localStorage.getItem(CONSENT_KEY)
  return saved === 'granted' || saved === 'denied' ? saved : 'unanswered'
}

export function SessionProvider({ children }: { children: ReactNode }) {
  const [consent, setConsent] = useState<Consent>(readConsent)
  const [events, setEvents] = useState<SessionEvent[]>([])
  const [version, setVersion] = useState(0)

  const refresh = useCallback(async () => {
    setEvents(await getJson<SessionEvent[]>('/session/events'))
    setVersion((current) => current + 1)
  }, [])

  useEffect(() => {
    // Mở lại trang giữa phiên thì lấy lại các thao tác đã ghi; máy chủ không trả lời thì từng khối tự báo lỗi
    getJson<SessionEvent[]>('/session/events').then(setEvents, () => undefined)
  }, [])

  const grantConsent = useCallback(async () => {
    await startSession()
    localStorage.setItem(CONSENT_KEY, 'granted')
    setConsent('granted')
    await refresh()
  }, [refresh])

  const denyConsent = useCallback(async () => {
    await endSession()
    localStorage.setItem(CONSENT_KEY, 'denied')
    setConsent('denied')
    await refresh()
  }, [refresh])

  const restart = useCallback(async () => {
    await endSession()
    await startSession()
    await refresh()
  }, [refresh])

  const record = useCallback(
    async (itemId: number, event: EventName) => {
      if (consent !== 'granted') return
      try {
        await postEvent(itemId, event)
      } catch (error) {
        // 409: cookie phiên đã mất, xin phiên mới rồi ghi lại
        if (!(error instanceof ApiError) || error.status !== 409) throw error
        await startSession()
        await postEvent(itemId, event)
      }
      await refresh()
    },
    [consent, refresh],
  )

  const state = useMemo<SessionState>(
    () => ({ consent, events, version, grantConsent, denyConsent, restart, record }),
    [consent, events, version, grantConsent, denyConsent, restart, record],
  )
  return <SessionContext value={state}>{children}</SessionContext>
}
