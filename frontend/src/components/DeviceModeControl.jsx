import { useState } from 'react'
import { Radio, RefreshCw } from 'lucide-react'
import { api, errorMessage } from '../services/api'
import { useApp, useResource } from '../context/AppContext'
import { ErrorState, LoadingState, formatDate } from './Common'
import SeverityBadge from './SeverityBadge'

export default function DeviceModeControl({ deviceId }) {
  const query = useResource(`/devices/${encodeURIComponent(deviceId)}/commands`)
  const { requestAdmin, refresh, notify } = useApp()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function send(command) {
    setBusy(true); setError('')
    try {
      await api.post(`/devices/${encodeURIComponent(deviceId)}/commands`, { command })
      refresh(); notify(`${command} requested. Waiting for the ESP32 acknowledgement.`)
    } catch (err) { setError(errorMessage(err)) }
    finally { setBusy(false) }
  }
  if (query.loading) return <LoadingState />
  if (query.error) return <ErrorState message={query.error} onRetry={query.refetch} />
  const state = query.data, latest = state.latest_command
  const pending = latest && ['PENDING', 'DELIVERED'].includes(latest.status)
  return <section className="device-control" aria-label="Physical ESP32 operating mode">
    <div className="control-heading"><h3><Radio size={17} />Physical ESP32 control</h3><button className="icon-button" onClick={query.refetch} aria-label="Refresh command status"><RefreshCw size={16} /></button></div>
    <dl className="facts-grid"><div><dt>Device-reported mode</dt><dd><strong>{state.current_mode || 'Not reported'}</strong></dd></div><div><dt>Mode last confirmed</dt><dd>{formatDate(state.confirmed_at)}{state.confirmation_source && <span className="cell-secondary">via {state.confirmation_source.toLowerCase()}</span>}</dd></div><div><dt>Last physical heartbeat</dt><dd>{formatDate(state.last_heartbeat_at)}</dd></div><div><dt>Latest command</dt><dd>{latest ? <>{latest.command}<span className="cell-secondary">{formatDate(latest.requested_at)}</span></> : 'No commands sent'}</dd></div></dl>
    <div className="control-actions">{['NORMAL', 'BURST', 'STATUS'].map(command => <button key={command} className={`button ${command === 'BURST' ? 'danger' : ''}`} disabled={busy || pending || !state.eligible || !state.configured} onClick={() => requestAdmin(() => send(command))}>{command}</button>)}{latest && <SeverityBadge value={latest.status} />}</div>
    {pending && <p className="control-note" role="status">Requested: {latest.command}. {latest.status === 'PENDING' ? 'Waiting for the ESP32 to poll.' : 'Delivered; waiting for acknowledgement.'} Expires {formatDate(latest.expires_at)}. The reported mode is not changed by clicking a button.</p>}
    {!state.eligible && <p className="control-note">Register this ESP32 with its actual MAC address before enabling remote commands.</p>}
    {!state.configured && <p className="control-note">Command credentials need configuration. Run scripts/configure_device_control.py, restart the backend, and upload the updated sketch.</p>}
    {latest?.error && <p className="form-error">{latest.error}</p>}{error && <ErrorState message={error} />}
  </section>
}
