import { useCallback, useEffect, useState } from 'react'

import { getErrorMessage } from '../utils/errors'

/**
 * Load data on mount and whenever `deps` change.
 * Ignores responses that arrive after the inputs changed (no flicker from stale requests).
 */
export function useApi<T>(fetcher: () => Promise<T>, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [version, setVersion] = useState(0)

  // eslint-disable-next-line react-hooks/exhaustive-deps
  const load = useCallback(fetcher, deps)

  useEffect(() => {
    let current = true
    setLoading(true)
    load()
      .then((result) => {
        if (!current) return
        setData(result)
        setError('')
      })
      .catch((err) => {
        if (current) setError(getErrorMessage(err))
      })
      .finally(() => {
        if (current) setLoading(false)
      })
    return () => {
      current = false
    }
  }, [load, version])

  const reload = useCallback(() => setVersion((v) => v + 1), [])
  return { data, error, loading, reload, setData }
}
