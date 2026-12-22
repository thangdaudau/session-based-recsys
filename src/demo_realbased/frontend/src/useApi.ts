import { useEffect, useState } from 'react'
import { ApiError, getJson } from './api.ts'

export interface ApiResult<T> {
  /** Giữ dữ liệu cũ trong lúc tải dữ liệu mới để trang không nhấp nháy. */
  data: T | null
  isLoading: boolean
  /** Mã HTTP, hoặc 0 khi không gọi được máy chủ. */
  errorStatus: number | null
}

interface Answer<T> {
  requestKey: string
  data: T | null
  errorStatus: number | null
}

/** Tải lại mỗi khi path hoặc version đổi; path là null thì chưa tải. */
export function useApi<T>(path: string | null, version = 0): ApiResult<T> {
  const [answer, setAnswer] = useState<Answer<T> | null>(null)
  const requestKey = `${version} ${path}`

  useEffect(() => {
    if (path === null) return
    const controller = new AbortController()
    const save = (data: T | null, errorStatus: number | null) => {
      if (!controller.signal.aborted) setAnswer({ requestKey, data, errorStatus })
    }
    getJson<T>(path, controller.signal).then(
      (data) => save(data, null),
      (error: unknown) => save(null, error instanceof ApiError ? error.status : 0),
    )
    return () => controller.abort()
  }, [path, requestKey])

  const isLoading = answer?.requestKey !== requestKey
  return { data: answer?.data ?? null, isLoading, errorStatus: isLoading ? null : answer.errorStatus }
}
