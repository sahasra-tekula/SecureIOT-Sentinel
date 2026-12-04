import { useEffect, useRef, useState } from 'react'
import { Smartphone, Play, Square, Radio } from 'lucide-react'
import { api, errorMessage } from '../services/api'
import { startBrowserHeartbeats } from '../services/browserClient'
import { useApp, useResource } from '../context/AppContext'
import { PageHeader, Panel, ErrorState, formatDate } from '../components/Common'
import SeverityBadge from '../components/SeverityBadge'

const sessionKey = 'sentinel-browser-simulation-v1'
function storedSession() {
  try { const value = JSON.parse(sessionStorage.getItem(sessionKey)); return value?.client_token && value?.device_id ? value : null }
  catch { return null }
}

export default function BrowserClient() {
  const [session, setSession] = useState(storedSession)
  const [running, setRunning] = useState(false)
  const [mode, setMode] = useState('NORMAL')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [results, setResults] = useState([])
  const [responses, setResponses] = useState(0)
  const [hidden, setHidden] = useState(document.hidden)
  const generator = useRef(null)
  const { refresh, statsQuery } = useApp()
  const device = useResource(session ? `/devices/${encodeURIComponent(session.device_id)}` : null)
  useEffect(() => { const visibility = () => setHidden(document.hidden); document.addEventListener('visibilitychange', visibility); return () => { document.removeEventListener('visibilitychange', visibility); generator.current?.stop() } }, [])
  async function create(event) {
    event.preventDefault(); setBusy(true); setError('')
    try {
      const { data } = await api.post('/simulations/browser-clients', { device_name: new FormData(event.currentTarget).get('device_name') })
      sessionStorage.setItem(sessionKey, JSON.stringify(data)); setSession(data); setResults([]); setResponses(0); refresh()
    } catch (err) { setError(errorMessage(err)) }
    finally { setBusy(false) }
  }
  function stop() { generator.current?.stop(); generator.current = null; setRunning(false); refresh() }
  function start() {
    setError(''); setResponses(0); setResults([])
    generator.current = startBrowserHeartbeats(session, { mode,
      onResult: result => { setResponses(count => count + 1); setResults(list => [{ ...result, received: new Date().toISOString() }, ...list].slice(0, 10)) },
      onError: err => { setError(errorMessage(err)); if ([401,403].includes(err?.response?.status)) stop() },
    })
    setRunning(true)
  }
  function changeMode(next) { setMode(next); generator.current?.setMode(next) }
  return <><PageHeader title="Browser heartbeat client" description="Turn this browser into a clearly labeled, simulated IoT participant." />
    <div className="simulation-disclosure"><Smartphone size={23} /><div><strong>This client does not read your phone’s MAC address</strong><p>The server assigns a synthetic MAC identity and documentation-only IP context. Requests use the real heartbeat API with source CONTROLLED_TEST. No app installation is needed.</p></div></div>
    <p className="page-note">On Android, open <a className="text-link" href={statsQuery.data?.mobile_client_url || '/browser-client'}>{statsQuery.data?.mobile_client_url || 'this page on the LAN frontend'}</a> while connected to the same reachable Wi-Fi network.</p>
    {error && <ErrorState message={error} />}
    {!session ? <Panel title="Create this browser’s simulated identity"><form className="browser-identity-form" onSubmit={create}><label>Device name<input name="device_name" placeholder="My Android phone browser" maxLength={80} required autoComplete="off" /></label><button className="button primary" disabled={busy}>{busy ? 'Creating…' : 'Create browser identity'}</button></form></Panel> : <>
      <Panel title={session.device_name} subtitle="Browser simulation · session credential scoped to this identity"><div className="simulation-controls"><dl className="facts-grid"><div><dt>Unique client ID</dt><dd className="mono">{session.device_id}</dd></div><div><dt>Synthetic MAC</dt><dd className="mono">{session.mac_address}</dd></div><div><dt>Simulated IP context</dt><dd className="mono">{session.ip_address}</dd></div><div><dt>Actual backend total</dt><dd>{device.data?.event_count ?? '—'}</dd></div></dl><div className="control-actions"><select aria-label="Browser client mode" value={mode} onChange={e => changeMode(e.target.value)}><option value="NORMAL">NORMAL · every 5 seconds</option><option value="BURST">BURST · every 200 ms</option></select>{running ? <button className="button danger" onClick={stop}><Square size={15} />Stop heartbeats</button> : <button className="button primary" onClick={start}><Play size={15} />Start heartbeats</button>}<span className="count-label">{responses} confirmed responses this run</span></div><p className="control-note">{running ? `Sending ${mode} traffic. Keep this page open and the phone awake.` : 'Stopped. Reloading preserves this identity, but transmission starts only when you choose Start.'} Administrators can trust this identity from the Simulation Lab. A fresh identity is initially untrusted.</p>{hidden && <p className="form-error">This tab is hidden. Mobile browsers may throttle timers or suspend requests, affecting BURST and online status.</p>}<button className="text-button browser-new-identity" disabled={running} onClick={() => { sessionStorage.removeItem(sessionKey); setSession(null); setResults([]) }}>Create another identity</button></div></Panel>
      <Panel title="Recent heartbeat responses" subtitle="Classifications and reasons returned by the existing backend">{results.length ? <div className="table-scroll"><table><thead><tr><th>Received</th><th>Event</th><th>Classification</th><th>Reason</th></tr></thead><tbody>{results.map(result => <tr key={result.event_id}><td>{formatDate(result.received)}</td><td className="mono">#{result.event_id}</td><td><SeverityBadge value={result.classification} /></td><td className="reason-cell">{result.reason}</td></tr>)}</tbody></table></div> : <div className="browser-waiting"><Radio size={20} /><p>No response yet. Start transmission to send a real request.</p></div>}</Panel>
    </>}
  </>
}
