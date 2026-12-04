import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { BrainCircuit, Check, FileSearch, RefreshCw, ShieldCheck } from 'lucide-react'
import { useApp, useResource } from '../context/AppContext'
import { api, errorMessage } from '../services/api'
import SeverityBadge from '../components/SeverityBadge'
import { EmptyState, ErrorState, LoadingState, PageHeader, Panel, Pagination, SourceLabel, categoryLabel, formatDate, incidentCode } from '../components/Common'

function Investigation({ id }) {
  const query = useResource(`/incidents/${id}`)
  const { requestAdmin, refresh, notify } = useApp()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const incident = query.data
  async function analyze() {
    setBusy(true); setError('')
    try { await api.post(`/incidents/${id}/analyze`); refresh(); notify('Incident analysis saved.') }
    catch (error) { setError(errorMessage(error)) }
    finally { setBusy(false) }
  }
  async function updateStatus(status) {
    try { await api.patch(`/alerts/${incident.alert_id}/status`, { status }); refresh(); notify(`Incident marked ${status.toLowerCase()}.`) }
    catch (error) { notify(errorMessage(error), 'error') }
  }
  if (query.loading) return <LoadingState />
  if (query.error) return <ErrorState message={query.error} onRetry={query.refetch} />
  const analysis = incident.analysis
  return <div className="investigation"><div className="investigation-heading"><div><div className="incident-meta"><span className="mono">{incidentCode(incident.id)}</span><SeverityBadge value={incident.severity} /><SourceLabel source={incident.source} /></div><h2>{categoryLabel(incident.category)}</h2></div><select aria-label="Update incident status" value={incident.status} onChange={e => { const status = e.target.value; requestAdmin(() => updateStatus(status)) }}><option value="OPEN">Open</option><option value="INVESTIGATING">Investigating</option><option value="RESOLVED">Resolved</option></select></div>
    <div className="evidence-block"><h3>Detection evidence</h3><p>{incident.reason}</p><dl className="facts-grid"><div><dt>Device ID</dt><dd className="mono">{incident.device_id}</dd></div><div><dt>Observed MAC</dt><dd className="mono">{incident.mac_address}</dd></div><div><dt>Expected MAC</dt><dd className="mono">{incident.expected_mac || 'Not registered'}</dd></div><div><dt>Reported IP</dt><dd className="mono">{incident.ip_address}</dd></div><div><dt>First detected</dt><dd>{formatDate(incident.opened_at)}</dd></div><div><dt>Last detected</dt><dd>{formatDate(incident.last_seen)}</dd></div><div><dt>Grouped events</dt><dd>{incident.occurrences}</dd></div><div><dt>Messages in rate window</dt><dd>{incident.message_count}</dd></div></dl></div>
    <div className="analysis-heading"><div><BrainCircuit size={19} /><h3>Incident analysis</h3></div><button className="button" disabled={busy} onClick={() => requestAdmin(analyze)}><RefreshCw size={15} className={busy ? 'working' : ''} />{busy ? 'Analyzing incident…' : analysis ? 'Regenerate analysis' : 'Analyze incident'}</button></div>{error && <ErrorState message={error} />}
    {analysis && <><div className="analysis-provenance"><SeverityBadge value={analysis.provenance} label={analysis.provenance === 'LLM' ? 'LLM-generated' : 'Deterministic fallback'} /><span>{formatDate(analysis.created_at)}{analysis.model ? ` · ${analysis.model}` : ''}</span></div><p className="analysis-summary">{analysis.summary}</p>{analysis.fallback_reason && <p className="fallback-note">{analysis.fallback_reason}</p>}<h3 className="recommendations-heading">Recommended next steps</h3><ol className="recommendations">{analysis.recommendations.map((action, index) => <li key={index}><span>{String(index + 1).padStart(2, '0')}</span><p>{action}</p></li>)}</ol></>}
    <div className="analysis-disclaimer"><ShieldCheck size={17} /><p>Analysis is advisory. Detection rules determine classification. No device authorization or network blocking is performed by AI. Client-reported MAC addresses do not prove physical identity.</p></div></div>
}

export default function AIIntelligence() {
  const [params, setParams] = useSearchParams()
  const offset = Math.max(0, Number(params.get('offset')) || 0)
  const query = useResource(`/incidents?limit=25&offset=${offset}`)
  const { statsQuery } = useApp()
  const id = params.get('incident') || query.data?.items[0]?.id
  return <><PageHeader title="AI incident intelligence" description="Turn detection evidence into a clear explanation and a considered next step."><span className="analysis-mode"><BrainCircuit size={16} />{statsQuery.data?.analysis_mode === 'LLM_ENABLED' ? 'LLM enabled · fallback ready' : 'Deterministic analysis active'}</span></PageHeader>
    {query.loading ? <LoadingState /> : query.error ? <ErrorState message={query.error} onRetry={query.refetch} /> : !query.data?.total ? <Panel title="Incident workspace"><EmptyState icon={FileSearch} title="Every investigation starts with a signal" description="When a detection creates an incident, its evidence, explanation, and recommended actions will be available here. Analysis works without an API key." /></Panel> : <div className="intelligence-layout"><section className="panel incident-list" aria-label="Select an incident"><div className="panel-heading"><h2>Incidents</h2><span className="count-label">{query.data.total}</span></div>{query.data.items.map(incident => <button key={incident.id} className={`incident-choice ${Number(id) === incident.id ? 'selected' : ''}`} onClick={() => { const next = new URLSearchParams(params); next.set('incident', incident.id); setParams(next) }}><span className="incident-choice-top"><span className="mono">{incidentCode(incident.id)}</span><SeverityBadge value={incident.severity} /></span><strong>{categoryLabel(incident.category)}</strong><span className="mono muted">{incident.device_id}</span><span className="incident-choice-bottom">{formatDate(incident.opened_at)}{incident.status === 'RESOLVED' && <Check size={13} />}</span></button>)}<Pagination total={query.data.total} offset={offset} onChange={value => { const next = new URLSearchParams(); next.set('offset', value); setParams(next) }} /></section><section className="panel investigation-panel">{id && <Investigation key={id} id={id} />}</section></div>}</>
}

