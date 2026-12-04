import { X } from 'lucide-react'
import { useResource } from '../context/AppContext'
import DeviceModeControl from './DeviceModeControl'
import SeverityBadge from './SeverityBadge'
import { deviceKindLabel } from '../services/topology'
import { Panel, LoadingState, ErrorState, EmptyState, formatDate, SourceLabel } from './Common'

export default function DeviceDetails({ id, close }) {
  const query = useResource(`/devices/${encodeURIComponent(id)}`)
  const d = query.data
  return <Panel title="Device details" action={<button className="icon-button" aria-label="Close device details" onClick={close}><X size={18} /></button>}>{query.loading ? <LoadingState /> : query.error ? <ErrorState message={query.error} /> : <><dl className="facts-grid device-facts"><div><dt>Device ID</dt><dd className="mono">{d.device_id}</dd></div><div><dt>Registered MAC</dt><dd className="mono">{d.expected_mac || 'Not registered'}</dd></div><div><dt>Last verified</dt><dd>{formatDate(d.last_verified_at)}</dd></div><div><dt>Registered</dt><dd>{formatDate(d.registered_at)}</dd></div><div><dt>Origin</dt><dd>{deviceKindLabel(d)}</dd></div><div><dt>IP context</dt><dd className="mono">{d.ip_address}</dd></div><div><dt>Recorded heartbeats</dt><dd>{d.event_count}</dd></div><div><dt>Latest classification</dt><dd>{d.latest_classification ? <SeverityBadge value={d.latest_classification} /> : "No heartbeat yet"}</dd></div></dl>{d.device_kind === 'PHYSICAL' && <DeviceModeControl deviceId={d.device_id} />}<div className="detail-subheading"><h3>Recent communication</h3><span className="muted">Latest 30 events</span></div>{d.recent_events.length ? <div className="table-scroll"><table><thead><tr><th>Received</th><th>Reported MAC</th><th>Classification</th><th>Source</th></tr></thead><tbody>{d.recent_events.map(event => <tr key={event.id}><td className="mono">{formatDate(event.received_at)}</td><td className="mono">{event.mac_address}</td><td><SeverityBadge value={event.classification} /></td><td><SourceLabel source={event.source} /></td></tr>)}</tbody></table></div> : <EmptyState compact title="No communication yet" description="Connect this device and send a heartbeat to verify its registered identity." />}</>}</Panel>
}

