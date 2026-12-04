import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Pause, Play, Radio } from 'lucide-react'
import { useApp, useResource } from '../context/AppContext'
import SeverityBadge from '../components/SeverityBadge'
import { EmptyState, ErrorState, LoadingState, PageHeader, Pagination, SearchField, SourceLabel, formatTime, fullDate } from '../components/Common'

export default function Monitoring() {
  const [params, setParams] = useSearchParams()
  const classification = params.get('classification') || ''
  const search = params.get('q') || ''
  const offset = Math.max(0, Number(params.get('offset')) || 0)
  const [paused, setPaused] = useState(false)
  const [snapshot, setSnapshot] = useState(null)
  const query = useResource(`/monitoring/events?limit=25&offset=${offset}&q=${encodeURIComponent(search)}${classification ? `&classification=${classification}` : ''}`)
  const { connection, statsQuery } = useApp()
  const data = paused ? snapshot : query.data
  function filter(key, value) { const next = new URLSearchParams(params); value ? next.set(key, value) : next.delete(key); if (key !== 'offset') next.delete('offset'); setParams(next, { replace: true }); setPaused(false) }
  function togglePause() { if (!paused) setSnapshot(query.data); setPaused(value => !value) }
  return <><PageHeader title="Live monitoring" description="Inspect every heartbeat and the rule behind its classification."><button className="button" onClick={togglePause} disabled={!query.data}>{paused ? <Play size={16} /> : <Pause size={16} />}{paused ? 'Resume stream' : 'Pause stream'}</button></PageHeader>
    <div className="monitor-status"><span className={`small-dot ${paused ? '' : connection === 'connected' ? 'green' : ''}`} /><strong>{paused ? 'Display paused' : connection === 'connected' ? 'Listening for heartbeats' : 'Waiting for connection'}</strong><span>{paused ? 'Detection and recording continue in the background.' : `${statsQuery.data?.total_events.toLocaleString() || 0} events recorded`}</span><span className="monitor-rule">Rate rule: &gt;{statsQuery.data?.rate_message_threshold || 20} messages / {statsQuery.data?.rate_window_seconds || 10}s</span></div>
    <section className="panel"><div className="table-toolbar"><div className="filter-tabs" role="group" aria-label="Classification filter">{['', 'AUTHORIZED', 'UNAUTHORIZED', 'SUSPICIOUS', 'ABNORMAL'].map(value => <button key={value} className={classification === value ? 'selected' : ''} aria-pressed={classification === value} onClick={() => filter('classification', value)}>{value ? value.charAt(0) + value.slice(1).toLowerCase() : 'All activity'}</button>)}</div><SearchField value={search} onChange={value => filter('q', value)} placeholder="Search identity or address…" /></div>
    {query.error && <ErrorState message={query.error} onRetry={query.refetch} />}{query.loading ? <LoadingState /> : data?.items.length ? <div className="table-scroll"><table className="events-table"><thead><tr><th>Received</th><th>Device identity</th><th>MAC / IP address</th><th>Classification</th><th>Detection reason</th><th>Source</th></tr></thead><tbody>{data.items.map(event => <tr key={event.id}><td className="mono muted" title={fullDate(event.received_at)}>{formatTime(event.received_at)}<span className="cell-secondary">#{event.id}</span></td><td className="mono">{event.device_id}<span className="cell-secondary">{event.communication_mode.toLowerCase()} mode</span></td><td className="mono">{event.mac_address}<span className="cell-secondary">{event.ip_address}</span></td><td><SeverityBadge value={event.classification} /></td><td className="reason-cell">{event.reason}</td><td><SourceLabel source={event.source} /></td></tr>)}</tbody></table></div> : !query.error && <EmptyState icon={Radio} title={classification || search ? 'No matching heartbeats' : 'Waiting for the first signal'} description={classification || search ? 'Change the classification filter or search to see more activity.' : 'Connect your ESP32 to Wi-Fi and point its heartbeat URL at this backend. Every incoming event will appear here.'} />}
    <Pagination total={data?.total || 0} offset={offset} onChange={value => filter('offset', String(value))} /></section><p className="page-note">Timestamps above are server receipt times. Reported MAC addresses and device IDs are unverified client assertions.</p></>
}

