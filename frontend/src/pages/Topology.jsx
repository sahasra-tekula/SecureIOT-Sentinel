import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Cpu, Database, Network, Server, ShieldCheck, Monitor, Smartphone, Laptop, ZoomIn, ZoomOut, List, X } from 'lucide-react'
import { useResource } from '../context/AppContext'
import DeviceDetails from '../components/DeviceDetails'
import SeverityBadge from '../components/SeverityBadge'
import { PageHeader, Panel, LoadingState, ErrorState, EmptyState, formatDate } from '../components/Common'
import { topologyTone, deviceKindLabel } from '../services/topology'

const width = 1240
const iconFor = device => device.device_kind === 'PHYSICAL' ? Cpu : ['MOBILE','BROWSER'].includes(device.device_type) ? Smartphone : device.device_type === 'LAPTOP' ? Laptop : Cpu

export default function Topology() {
  const query = useResource('/topology')
  const [selectedId, setSelectedId] = useState(null)
  const [zoom, setZoom] = useState(0.85)
  const [list, setList] = useState(false)
  const data = query.data
  const devices = data?.devices || []
  const height = Math.max(600, devices.length * 142 + 140)
  const center = Math.round(height / 2)
  const selected = devices.find(d => d.device_id === selectedId)
  return <><PageHeader title="Network Topology" description="Follow the identities and heartbeat traffic participating in Sentinel."><button className="button" onClick={() => setList(value => !value)}><List size={16} />{list ? 'Show graph' : 'Device list'}</button></PageHeader>
    <div className="simulation-disclosure"><Network size={22} /><div><strong>A logical application topology</strong><p>Only registered, explicitly created, or observed identities appear. Traffic links represent recorded API requests. Router connections are context, not a scan of Wi-Fi clients.</p></div></div>
    {query.loading ? <LoadingState /> : query.error ? <ErrorState message={query.error} onRetry={query.refetch} /> : !devices.length ? <Panel title="Application participants"><EmptyState icon={Network} title="No device identities yet" description="Register your ESP32, create a simulation, or receive a heartbeat. Network nodes will come from those actual records." action={<Link to="/simulation-lab" className="button">Open Simulation Lab</Link>} /></Panel> : <>
      <section className="panel"><div className="table-toolbar"><div className="toolbar-title"><h2>{devices.length} participating identities</h2></div><div className="topology-legend"><span className="trusted">Trusted</span><span className="unauthorized">Unauthorized</span><span className="suspicious">Suspicious / abnormal</span><span className="offline">Offline</span></div>{!list && <div className="row-actions"><button className="icon-button" aria-label="Zoom out" disabled={zoom <= 0.5} onClick={() => setZoom(value => Math.max(.5, value - .15))}><ZoomOut size={18} /></button><span className="count-label">{Math.round(zoom * 100)}%</span><button className="icon-button" aria-label="Zoom in" disabled={zoom >= 1.3} onClick={() => setZoom(value => Math.min(1.3, value + .15))}><ZoomIn size={18} /></button></div>}</div>
      {list ? <div className="table-scroll"><table><thead><tr><th>Device</th><th>Type</th><th>Activity</th><th>Trust / classification</th><th>Last seen</th><th>Details</th></tr></thead><tbody>{devices.map(device => <tr key={device.device_id}><td>{device.device_name}<span className="cell-secondary mono">{device.device_id}</span></td><td>{deviceKindLabel(device)}</td><td><SeverityBadge value={device.activity_status} /></td><td><SeverityBadge value={device.authorization} />{device.latest_classification && <span className="cell-secondary"><SeverityBadge value={device.latest_classification} /></span>}</td><td>{formatDate(device.last_seen)}</td><td><button className="button" onClick={() => setSelectedId(device.device_id)}>Inspect</button></td></tr>)}</tbody></table></div> : <div className="topology-viewport" tabIndex={0} role="region" aria-label="Scrollable logical network graph"><div className="topology-size" style={{width:width*zoom,height:height*zoom}}><div className="topology-canvas" style={{width,height,transform:`scale(${zoom})`}}><svg className="topology-links" width={width} height={height} aria-hidden="true"><defs><marker id="topology-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="currentColor" /></marker></defs>{devices.map((device,index) => {
        if (!device.event_count) return null
        const y=130+index*142+60
        return <g className={`graph-link ${topologyTone(device)}`} key={device.device_id}><path d={`M 260 ${y} C 360 ${y}, 355 ${center-30}, 450 ${center-30}`} markerEnd="url(#topology-arrow)" /><text x={280} y={y-8}>{device.event_count} recorded</text></g>
      })}<path className="architecture-edge" d={`M 650 ${center-30} H 720`} markerEnd="url(#topology-arrow)" /><path className="architecture-edge" d={`M 820 ${center+20} V ${center+110}`} markerEnd="url(#topology-arrow)" /><path className="architecture-edge" d={`M 550 ${center-80} V ${center-140} H 1080 V ${center-80}`} markerEnd="url(#topology-arrow)" />{devices.map((device,index) => device.device_kind==='PHYSICAL' && device.event_count ? <path key={`context-${device.device_id}`} className="context-edge" d={`M 140 78 V ${130+index*142}`} /> : null)}</svg>
        <div className="network-context-node"><Network size={18} /><div><strong>Wi-Fi / LAN context</strong><small>Configured network · not discovered</small></div></div>
        {devices.map((device,index) => { const Icon=iconFor(device); return <button key={device.device_id} className={`topology-device ${topologyTone(device)} ${selectedId===device.device_id?'selected':''}`} style={{left:30,top:130+index*142}} onClick={() => setSelectedId(device.device_id)} aria-label={`Inspect ${device.device_id}`}><span className="topology-device-title"><Icon size={18} /><strong>{device.device_name}</strong></span><span className="mono topology-id">{device.device_id}</span><span className="topology-kind">{deviceKindLabel(device)} · {device.activity_status.toLowerCase()}</span><span className="topology-node-address mono">{device.ip_address}</span><span className="topology-node-footer">{device.latest_classification || 'No heartbeat yet'}<small>{formatDate(device.last_seen)}</small></span></button> })}
        <div className="infrastructure-node" style={{left:450,top:center-80}}><Server size={23} /><h3>FastAPI</h3><p>Heartbeat & command API</p><small>Actual endpoint traffic</small></div><div className="infrastructure-node" style={{left:720,top:center-80}}><ShieldCheck size={23} /><h3>Detection engine</h3><p>Identity · whitelist · rate</p><small>Deterministic rules</small></div><div className="infrastructure-node" style={{left:720,top:center+110}}><Database size={23} /><h3>SQLite database</h3><p>Events · incidents · commands</p><small>Persistent records</small></div><div className="infrastructure-node" style={{left:990,top:center-80}}><Monitor size={23} /><h3>React dashboard</h3><p>REST + WebSocket updates</p><small>Application monitoring</small></div>
      </div></div></div>}
      <div className="panel-footnote">{list ? 'Select Inspect to open the actual device record.' : 'Scroll to pan. Zoom or switch to Device list on smaller screens.'}<span>Offline links show historical traffic.</span></div></section>
      {selected && <DeviceDetails id={selected.device_id} close={() => setSelectedId(null)} />}
    </>}
  </>
}
