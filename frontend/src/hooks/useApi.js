import { useEffect, useState } from 'react'
import { api, errorMessage } from '../services/api'

export function useApi(path, revision = 0) {
  const [state, setState] = useState({ path: null, data: null, error: null, loading: true })
  const [retry, setRetry] = useState(0)
  useEffect(() => {
    if (!path) { setState({ path, data: null, error: null, loading: false }); return }
    const controller = new AbortController()
    api.get(path, { signal: controller.signal }).then(({ data }) => {
      setState({ path, data, error: null, loading: false })
    }).catch(error => {
      if (!controller.signal.aborted) setState(current => ({ path, data: current.path === path ? current.data : null, error: errorMessage(error), loading: false }))
    })
    return () => controller.abort()
  }, [path, revision, retry])
  return { ...(state.path === path ? state : { data: null, error: null, loading: !!path }), refetch: () => setRetry(value => value + 1) }
}

