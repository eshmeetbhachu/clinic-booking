import { useEffect, useState } from 'react'

/**
 * Loads data from the API when the page opens, and again when `load` changes.
 * `result` is null while loading, then { data } or { error }.
 * Pass a stable function: one from api.js, or one made with useCallback.
 */
export function useLoad(load) {
  const [attempt, setAttempt] = useState(1)
  const [loaded, setLoaded] = useState(null)

  useEffect(() => {
    let ignore = false
    load().then((result) => {
      if (!ignore) setLoaded({ load, attempt, result })
    })
    return () => {
      ignore = true
    }
  }, [load, attempt])

  // An answer to an earlier request doesn't count.
  const isCurrent = loaded?.load === load && loaded.attempt === attempt
  return {
    result: isCurrent ? loaded.result : null,
    reload: () => setAttempt((previous) => previous + 1),
  }
}
