import { useState } from 'react'
import { Check, X } from 'lucide-react'
import { api, errorMessage } from '../services/api'
import { useApp } from '../context/AppContext'
export default function RegisterDevice({ onClose, initialDevice }) {
  const { refresh, notify } = useApp()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit(event) {
    event.preventDefault(); setBusy(true); setError('')
    const payload = Object.fromEntries(new FormData(event.currentTarget))
    try { await api.post('/devices/register', payload); refresh(); notify('Device added to the trusted whitelist.'); onClose() }
    catch (error) { setError(errorMessage(error)) }
    finally { setBusy(false) }
  }
  return <section className="panel registration-panel"><div className="panel-heading"><div><h2>Register a trusted device</h2><p>Device ID must exactly match the sending client. Customize the name, and verify the station MAC and device IP.</p></div><button className="icon-button" aria-label="Close registration" onClick={onClose}><X size={19} /></button></div><form className="registration-form" onSubmit={submit}><label>Device name<input name="device_name" defaultValue={initialDevice?.device_name || ''} placeholder="Entrance CCTV camera" maxLength={80} required autoFocus /></label><label>Device ID<input name="device_id" defaultValue={initialDevice?.device_id || ''} readOnly={!!initialDevice} placeholder="CCTV-ESP32-01" maxLength={64} pattern={'[A-Za-z0-9_\\-]+'} required /></label><label>MAC identity<input name="mac_address" defaultValue={initialDevice?.mac_address || ''} readOnly={!!initialDevice} placeholder="AA:BB:CC:DD:EE:FF" pattern={'([0-9a-fA-F]{2}[:\\-]){5}[0-9a-fA-F]{2}'} required /></label><label>Current IP address<input name="ip_address" defaultValue={initialDevice?.ip_address || ''} placeholder="192.168.29.50" required /></label>{error && <p className="form-error" role="alert">{error}</p>}<div className="form-footer"><span>For hardware, copy ID/MAC/IP from STATUS. Use the ESP32 IP, not the backend computer IP. Detected identities keep their exact ID and MAC.</span><button className="button primary" disabled={busy}><Check size={16} />{busy ? 'Registering…' : 'Register device'}</button></div></form></section>
}

