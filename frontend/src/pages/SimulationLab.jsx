import { useState } from 'react'
import { Link } from 'react-router-dom'
import { FlaskConical, Plus, Smartphone, Laptop, Radio } from 'lucide-react'
import { useApp, useResource } from '../context/AppContext'
import { api, errorMessage } from '../services/api'
import SeverityBadge from '../components/SeverityBadge'
import { PageHeader, Panel, LoadingState, ErrorState, EmptyState, formatDate, SourceLabel } from '../components/Common'

const presets = [
  { device_id: 'MOBILE-ANDROID-01', device_name: 'Simulated Android device', simulator_type: 'MOBILE' },
  { device_id: 'LAPTOP-IOT-01', device_name: 'Simulated laptop device', simulator_type: 'LAPTOP' },
  { device_id: 'UNKNOWN-DEVICE-04', device_name: 'Unknown simulated device', simulator_type: 'UNKNOWN' },
]

function SimulationActivity({ deviceId }) {
  const query = useResource(`/monitoring/events?device_id=${encodeURIComponent(deviceId)}&limit=10`)
  return <Panel title="Recent simulation activity" subtitle="Actual responses from the shared detection engine">{query.loading ? <LoadingState /> : query.error ? <ErrorState message={query.error} /> : query.data?.items.length ? <div className="table-scroll"><table><thead><tr><th>Received</th><th>Reported MAC</th><th>Classification</th><th>Reason</th></tr></thead><tbody>{query.data.items.map(event => <tr key={event.id}><td className="mono">{formatDate(event.received_at)}</td><td className="mono">{event.mac_address}</td><td><SeverityBadge value={event.classification} /></td><td className="reason-cell">{event.reason}</td></tr>)}</tbody></table></div> : <EmptyState compact icon={Radio} title="No heartbeat from this identity yet" description="Send one heartbeat or start its generator to see real detection results." />}</Panel>
}

export default function SimulationLab() {
  const query = useResource('/simulations')
  const { requestAdmin, refresh, notify } = useApp()
  const [selectedId, setSelectedId] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [custom, setCustom] = useState(false)
  const profiles = query.data || []
  const selected = profiles.find(profile => profile.device_id === selectedId) || profiles[0]
  async function perform(action, success) {
    setBusy(true); setError('')
    try { const result = await action(); refresh(); if (success) notify(success); return result }
    catch (err) { setError(errorMessage(err)) }
    finally { setBusy(false) }
  }
  function create(profile) {
    requestAdmin(() => perform(async () => { await api.post('/simulations/devices', profile); setSelectedId(profile.device_id); setCustom(false) }, 'Simulated identity created. Choose a heartbeat action to generate activity.'))
  }
  function action(name, mode) {
    const id = selected.device_id
    requestAdmin(() => perform(() => api.post(`/simulations/${encodeURIComponent(id)}/${name}`, mode ? { mode } : {}), name === 'mismatch' ? 'Controlled identity-mismatch request sent to the detection engine.' : `${name === 'stop' ? 'Generator stopped' : name === 'start' ? `${mode} generator started` : 'Heartbeat delivered'}.`))
  }
  function trust() {
    requestAdmin(() => perform(() => selected.authorization === 'TRUSTED'
      ? api.delete(`/devices/${encodeURIComponent(selected.device_id)}`)
      : api.post('/devices/register', Object.fromEntries(['device_id','device_name','mac_address','ip_address'].map(key => [key, selected[key]]))), selected.authorization === 'TRUSTED' ? 'Simulated identity removed from whitelist.' : 'Simulated identity registered as trusted.'))
  }
  function submitCustom(event) { event.preventDefault(); create(Object.fromEntries(new FormData(event.currentTarget))) }
  return <><PageHeader title="Multi-Device Simulation Lab" description="Generate controlled traffic through the same endpoint as your physical ESP32."><Link className="button" to="/browser-client"><Smartphone size={16} />Browser client</Link><button className="button primary" onClick={() => requestAdmin(() => setCustom(value => !value))}><Plus size={16} />Create identity</button></PageHeader>
    <div className="simulation-disclosure"><FlaskConical size={21} /><div><strong>Controlled software traffic</strong><p>Every request is labeled CONTROLLED_TEST. MAC identities and 192.0.2.x addresses are simulated. Your physical ESP32 is managed separately on Devices.</p></div></div>
    {error && <ErrorState message={error} />}
    {custom && <Panel title="Create a simulated identity"><form className="registration-form simulation-create" onSubmit={submitCustom}><label>Device ID<input name="device_id" required maxLength={64} pattern={'[A-Za-z0-9_\\-]+'} placeholder="LAB-SENSOR-01" /></label><label>Device name<input name="device_name" required maxLength={80} placeholder="Controlled lab sensor" /></label><label>Simulation type<select name="simulator_type"><option value="UNKNOWN">Generic / unknown</option><option value="MOBILE">Mobile</option><option value="LAPTOP">Laptop</option></select></label><button className="button primary" disabled={busy}>Create identity</button></form></Panel>}
    <section className="simulation-presets" aria-label="Available identity templates"><span>Quick-create templates</span>{presets.map(profile => <button className="button" key={profile.device_id} disabled={busy || profiles.some(item => item.device_id === profile.device_id)} onClick={() => create(profile)}><Plus size={13} />{profile.device_id}</button>)}</section>
    {query.loading ? <LoadingState /> : query.error ? <ErrorState message={query.error} onRetry={query.refetch} /> : !profiles.length ? <Panel title="Simulation inventory"><EmptyState icon={FlaskConical} title="Create your first simulated identity" description="Choose a template or create a named identity. No events or alerts are generated until you send actual heartbeat requests." /></Panel> : <><section className="panel"><div className="panel-heading"><h2>Simulated identities</h2><span className="count-label">{profiles.length}</span></div><div className="table-scroll"><table><thead><tr><th>Device identity</th><th>Trust / activity</th><th>Heartbeats</th><th>Latest classification</th><th>Generator</th><th>Inspect</th></tr></thead><tbody>{profiles.map(profile => <tr key={profile.device_id} className={selected?.device_id === profile.device_id ? 'selected-data-row' : ''}><td><strong>{profile.device_name}</strong><span className="cell-secondary mono">{profile.device_id}</span><span className="cell-secondary">Simulated · {profile.simulator_type.toLowerCase()}</span></td><td><SeverityBadge value={profile.authorization} /><span className="cell-secondary"><SeverityBadge value={profile.activity_status} /></span></td><td className="mono">{profile.event_count}</td><td>{profile.latest_classification ? <SeverityBadge value={profile.latest_classification} /> : <span className="muted">No heartbeat yet</span>}</td><td>{profile.simulator_type === 'BROWSER' ? 'External browser' : profile.running ? `${profile.generator_mode} · running` : 'Stopped'}<span className="cell-secondary">{formatDate(profile.last_seen)}</span></td><td><button className="button" onClick={() => setSelectedId(profile.device_id)}>Select</button></td></tr>)}</tbody></table></div></section>
    {selected && <><Panel title={selected.device_id} subtitle={selected.device_name}><div className="simulation-controls"><dl className="facts-grid"><div><dt>Simulated MAC identity</dt><dd className="mono">{selected.mac_address}</dd></div><div><dt>Simulated IP context</dt><dd className="mono">{selected.ip_address}</dd></div><div><dt>Actual heartbeat count</dt><dd>{selected.event_count}</dd></div><div><dt>Traffic source</dt><dd><SourceLabel source="CONTROLLED_TEST" /></dd></div></dl><div className="control-actions"><button className="button" disabled={busy} onClick={trust}>{selected.authorization === 'TRUSTED' ? 'Unregister test device' : 'Register as trusted'}</button><button className="button" disabled={busy} onClick={() => action('heartbeat', 'NORMAL')}>Send one heartbeat</button><button className="button danger" disabled={busy || selected.authorization !== 'TRUSTED'} onClick={() => action('mismatch')}>Simulate identity mismatch</button></div>{selected.simulator_type !== 'BROWSER' ? <div className="control-actions"><button className="button primary" disabled={busy} onClick={() => action('start', 'NORMAL')}>Start NORMAL · 5s</button><button className="button danger" disabled={busy} onClick={() => action('start', 'BURST')}>Start BURST · 200ms</button><button className="button" disabled={busy || !selected.running} onClick={() => action('stop')}>Stop generator</button></div> : <p className="control-note">Browser-generated transmission is started and stopped on the browser client page.</p>}{selected.last_error && <p className="form-error">{selected.last_error}</p>}<p className="control-note">Mismatch testing submits a different MAC field for this registered ID. It does not change a network interface or verify physical spoofing. Generators stop when the backend shuts down.</p></div></Panel><SimulationActivity deviceId={selected.device_id} /></>}
    </>}
    <div className="simulation-client-links"><Link to="/browser-client" className="text-link"><Smartphone size={16} />Open Android/browser heartbeat client</Link><span><Laptop size={16} />Laptop client: scripts/laptop_simulator.py</span></div></>
}
