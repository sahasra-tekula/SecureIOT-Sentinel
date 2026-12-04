import { useEffect, useRef, useState } from 'react'
import { LockKeyhole, X } from 'lucide-react'
import { api, clearCredentials, errorMessage, setCredentials } from '../services/api'
import { useApp } from '../context/AppContext'
export default function AuthDialog() {
  const { loginOpen, closeLogin, signedIn } = useApp()
  const dialog = useRef(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => { if (loginOpen) { setError(''); dialog.current.showModal() } else dialog.current.close() }, [loginOpen])
  async function submit(event) {
    event.preventDefault(); setBusy(true); setError('')
    const form = new FormData(event.currentTarget)
    setCredentials(form.get('username'), form.get('password'))
    try { const { data } = await api.get('/auth/me'); signedIn(data.username); event.target.reset() }
    catch (error) { clearCredentials(); setError(errorMessage(error)) }
    finally { setBusy(false) }
  }
  return <dialog ref={dialog} className="auth-dialog" onCancel={closeLogin} aria-labelledby="auth-title"><div className="dialog-heading"><span className="empty-icon"><LockKeyhole size={23} /></span><button className="icon-button" aria-label="Close sign in" onClick={closeLogin}><X size={20} /></button></div><h2 id="auth-title">Administrator sign in</h2><p>Manage trusted devices and investigate incidents.</p><form onSubmit={submit}><label>Username<input name="username" autoComplete="username" defaultValue="admin" required autoFocus /></label><label>Password<input name="password" type="password" autoComplete="current-password" required /></label>{error && <p className="form-error" role="alert">{error}</p>}<button className="button primary full-width" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button></form><p className="dialog-note">Credentials are configured in your backend environment. Your session stays in memory.</p></dialog>
}

