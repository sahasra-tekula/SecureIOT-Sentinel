import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import { useApi } from '../hooks/useApi'
import { connectLive } from '../services/websocket'
import { clearCredentials } from '../services/api'

export const AppContext = createContext(null)
export const useApp = () => useContext(AppContext)
export function useResource(path) {
  const { revision } = useApp()
  return useApi(path, revision)
}

export function AppProvider({ children }) {
  const [revision, setRevision] = useState(0)
  const [connection, setConnection] = useState('connecting')
  const [user, setUser] = useState(null)
  const [loginOpen, setLoginOpen] = useState(false)
  const [toast, setToast] = useState(null)
  const pendingAction = useRef(null)
  const toastTimer = useRef(null)
  const refresh = useCallback(() => setRevision(value => value + 1), [])
  const statsQuery = useApi('/dashboard/stats', revision)
  useEffect(() => {
    let updateTimer
    const disconnect = connectLive(setConnection, () => {
      if (!updateTimer) updateTimer = setTimeout(() => { updateTimer = null; refresh() }, 500)
    })
    return () => { disconnect(); clearTimeout(updateTimer) }
  }, [refresh])
  useEffect(() => () => clearTimeout(toastTimer.current), [])
  function notify(message, tone = 'success') {
    clearTimeout(toastTimer.current)
    setToast({ message, tone })
    toastTimer.current = setTimeout(() => setToast(null), 5000)
  }
  function requestAdmin(action) {
    if (user) action?.()
    else { pendingAction.current = action; setLoginOpen(true) }
  }
  function signedIn(name) {
    setUser(name); setLoginOpen(false); notify('Signed in as administrator.')
    const action = pendingAction.current; pendingAction.current = null; action?.()
  }
  function signOut() { clearCredentials(); setUser(null); notify('Administrator session ended.') }
  function closeLogin() { setLoginOpen(false); pendingAction.current = null }
  return <AppContext.Provider value={{ revision, connection, refresh, statsQuery, user, requestAdmin,
    loginOpen, closeLogin, signedIn, signOut, toast, notify }}>{children}</AppContext.Provider>
}

