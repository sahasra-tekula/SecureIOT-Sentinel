import { useSearchParams } from 'react-router-dom'
import { ShieldCheck } from 'lucide-react'
import { useResource } from '../context/AppContext'
import AlertTable from '../components/AlertTable'
import { EmptyState, ErrorState, LoadingState, PageHeader, Pagination } from '../components/Common'

export default function Alerts() {
  const [params, setParams] = useSearchParams()
  const offset = Math.max(0, Number(params.get('offset')) || 0)
  const filters = ['severity', 'category', 'status']
  const queryParams = new URLSearchParams({ limit: '25', offset: String(offset) })
  filters.forEach(key => { if (params.get(key)) queryParams.set(key, params.get(key)) })
  const query = useResource(`/alerts?${queryParams}`)
  function filter(key, value) { const next = new URLSearchParams(params); value ? next.set(key, value) : next.delete(key); if (key !== 'offset') next.delete('offset'); setParams(next, { replace: true }) }
  return <><PageHeader title="Security alerts" description="Prioritize threats, inspect the evidence, and track every investigation." />
    <section className="panel"><div className="table-toolbar"><div className="toolbar-title"><h2>Detection log</h2><span className="count-label">{query.data?.total || 0} alerts</span></div><div className="filter-controls"><select aria-label="Severity filter" value={params.get('severity') || ''} onChange={e => filter('severity', e.target.value)}><option value="">All severities</option>{['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map(value => <option key={value} value={value}>{value.charAt(0) + value.slice(1).toLowerCase()}</option>)}</select><select aria-label="Threat category filter" value={params.get('category') || ''} onChange={e => filter('category', e.target.value)}><option value="">All categories</option><option value="UNAUTHORIZED_DEVICE">Unregistered device</option><option value="MAC_MISMATCH">Identity mismatch</option><option value="ABNORMAL_COMMUNICATION">Abnormal communication</option></select><select aria-label="Incident status filter" value={params.get('status') || ''} onChange={e => filter('status', e.target.value)}><option value="">All statuses</option><option value="OPEN">Open</option><option value="INVESTIGATING">Investigating</option><option value="RESOLVED">Resolved</option></select></div></div>
    {query.loading ? <LoadingState /> : query.error ? <ErrorState message={query.error} onRetry={query.refetch} /> : query.data?.items.length ? <AlertTable alerts={query.data.items} /> : <EmptyState title={filters.some(key => params.get(key)) ? 'No alerts match these filters' : 'No security alerts recorded'} icon={ShieldCheck} description="Detections appear automatically when a device is unregistered, reports a mismatched identity, or exceeds the rate threshold." />}
    <Pagination total={query.data?.total || 0} offset={offset} onChange={value => filter('offset', String(value))} /></section><p className="page-note">Repeated activity is grouped into one incident while each heartbeat remains in the communication log. Open an incident to update its status.</p></>
}

