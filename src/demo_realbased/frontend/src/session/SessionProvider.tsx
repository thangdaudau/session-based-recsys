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
  const [hasFailed, setHasFailed] = useState(false)

  const refresh = useCallback(async () => {
    setEvents(await getJson<SessionEvent[]>('/session/events'))
    setVersion((current) => current + 1)
  }, [])

  useEffect(() => {
    // Mở lại trang giữa phiên thì lấy lại các thao tác đã ghi; máy chủ không trả lời thì từng khối tự báo lỗi
    getJson<SessionEvent[]>('/session/events').then(setEvents, () => undefined)
  }, [])

  /** Mọi thao tác đổi phiên đi qua đây: xong thì tải lại phiên, hỏng thì báo cho khách. */
  const changeSession = useCallback(
    async (change: () => Promise<void>) => {
      try {
        await change()
        await refresh()
        setHasFailed(false)
      } catch {
        setHasFailed(true)
      }
    },
    [refresh],
  )

  const saveConsent = useCallback((answer: 'granted' | 'denied') => {
    localStorage.setItem(CONSENT_KEY, answer)
    setConsent(answer)
  }, [])

  const grantConsent = useCallback(
    () =>
      changeSession(async () => {
        await startSession()
        saveConsent('granted')
      }),
    [changeSession, saveConsent],
  )

  const denyConsent = useCallback(
    () =>
      changeSession(async () => {
        await endSession()
        saveConsent('denied')
      }),
    [changeSession, saveConsent],
  )

  const restart = useCallback(
    () =>
      changeSession(async () => {
        await endSession()
        await startSession()
      }),
    [changeSession],
  )

  const record = useCallback(
    async (itemId: number, event: EventName) => {
      if (consent !== 'granted') return
      await changeSession(async () => {
        try {
          await postEvent(itemId, event)
        } catch (error) {
          // 409: cookie phiên đã mất, xin phiên mới rồi ghi lại
          if (!(error instanceof ApiError) || error.status !== 409) throw error
          await startSession()
          await postEvent(itemId, event)
        }
      })
    },
    [consent, changeSession],
  )

  const state = useMemo<SessionState>(
    () => ({ consent, events, version, hasFailed, grantConsent, denyConsent, restart, record }),
    [consent, events, version, hasFailed, grantConsent, denyConsent, restart, record],
  )
  return <SessionContext value={state}>{children}</SessionContext>
}
