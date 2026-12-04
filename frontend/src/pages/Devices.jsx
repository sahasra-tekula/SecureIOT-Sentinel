import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Cpu, Plus, ShieldAlert, X } from 'lucide-react'
import { useApp, useResource } from '../context/AppContext'
import { api, errorMessage } from '../services/api'
import DeviceTable from '../components/DeviceTable'
import RegisterDevice from '../components/RegisterDevice'
import DeviceDetails from '../components/DeviceDetails'
import { EmptyState, ErrorState, LoadingState, PageHeader, Panel, SearchField, formatDate, SourceLabel } from '../components/Common'


export default function Devices() {
  const query = useResource('/devices')
  const { requestAdmin, user, notify, refresh } = useApp()
  const [params, setParams] = useSearchParams()
  const [registerOpen, setRegisterOpen] = useState(false)
  const [registrationDevice, setRegistrationDevice] = useState(null)
  const [selected, setSelected] = useState(null)
  const [removing, setRemoving] = useState(null)
  const [busy, setBusy] = useState(false)
  const search = params.get('q') || ''
  const filter = params.get('filter') || 'all'
  useEffect(() => { if (params.get('register') && user) setRegisterOpen(true) }, [params, user])
  const setFilter = (key, value) => { const next = new URLSearchParams(params); value ? next.set(key, value) : next.delete(key); setParams(next, { replace: true }) }
  const filtered = (query.data || []).filter(device => [device.device_id, device.device_name, device.mac_address, device.ip_address].some(value => value.toLowerCase().includes(search.toLowerCase())) && (filter === 'all' || device.authorization.toLowerCase() === filter || (device.display_status || device.status).toLowerCase() === filter || (device.device_kind || 'UNKNOWN').toLowerCase() === filter))
  function closeRegistration() { setRegisterOpen(false); setRegistrationDevice(null); const next = new URLSearchParams(params); next.delete('register'); setParams(next, { replace: true }) }
  async function remove() {
    setBusy(true)
    try { await api.delete(`/devices/${encodeURIComponent(removing.device_id)}`); notify('Device removed from whitelist. Communication history retained.'); setRemoving(null); refresh() }
    catch (error) { notify(errorMessage(error), 'error') }
    finally { setBusy(false) }
  }
  return <><PageHeader title="Device management" description="Trust the devices you know. Investigate the ones you don’t."><button className="button primary" onClick={() => requestAdmin(() => setRegisterOpen(true))}><Plus size={17} />Register device</button></PageHeader>
    {registerOpen && <RegisterDevice key={registrationDevice?.device_id || 'new'} initialDevice={registrationDevice} onClose={closeRegistration} />}
    {removing && <div className="confirmation"><ShieldAlert size={20} /><div><strong>Remove {removing.device_name} from the whitelist?</strong><p>Future heartbeats will be classified as unauthorized. Existing logs are retained.</p></div><button className="button" onClick={() => setRemoving(null)} disabled={busy}>Cancel</button><button className="button danger" onClick={remove} disabled={busy}>{busy ? 'Removing…' : 'Remove device'}</button></div>}
    <section className="panel"><div className="table-toolbar"><div className="toolbar-title"><h2>Device inventory</h2><span className="count-label">{query.data?.length || 0} devices</span></div><div className="filter-controls"><SearchField value={search} onChange={value => setFilter('q', value)} /><select aria-label="Filter devices" value={filter} onChange={e => setFilter('filter', e.target.value)}><option value="all">All devices</option><option value="trusted">Trusted</option><option value="untrusted">Untrusted</option><option value="online">Online</option><option value="offline">Offline</option><option value="physical">Physical ESP32</option><option value="simulated">Simulated</option><option value="unknown">Origin unverified</option></select></div></div>
    {query.loading ? <LoadingState /> : query.error ? <ErrorState message={query.error} onRetry={query.refetch} /> : filtered.length ? <DeviceTable devices={filtered} onInspect={setSelected} onRemove={device => requestAdmin(() => setRemoving(device))} onRegister={device => requestAdmin(() => { setRegistrationDevice(device); setRegisterOpen(true) })} /> : <EmptyState icon={Cpu} title={query.data?.length ? 'No matching devices' : 'Your device inventory starts here'} description={query.data?.length ? 'Try another search or change the authorization filter.' : 'Register the actual MAC address of your ESP32. Unregistered identities will also appear here when they send a heartbeat.'} action={!query.data?.length && <button className="button" onClick={() => requestAdmin(() => setRegisterOpen(true))}><Plus size={16} />Register your ESP32</button>} />}</section>
    {selected && <DeviceDetails key={selected} id={selected} close={() => setSelected(null)} />}
    <p className="page-note">Online status requires a recent heartbeat with a matching registered identity. IP address changes are allowed for DHCP.</p></>
}

