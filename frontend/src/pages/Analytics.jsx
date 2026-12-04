import { useState } from 'react'
import { ChartNoAxesCombined } from 'lucide-react'
import { useResource } from '../context/AppContext'
import { ActivityChart, ActivityBreakdown, DistributionChart } from '../components/ActivityChart'
import { EmptyState, ErrorState, LoadingState, PageHeader, Panel } from '../components/Common'
export default function Analytics() {
  const [hours, setHours] = useState(24)
  const query = useResource(`/analytics?hours=${hours}`)
  const data = query.data
  return <><PageHeader title="Network analytics" description="Understand activity patterns, threat distribution, and device behavior."><select aria-label="Analytics time range" value={hours} onChange={e => setHours(Number(e.target.value))}><option value={1}>Last hour</option><option value={6}>Last 6 hours</option><option value={24}>Last 24 hours</option><option value={168}>Last 7 days</option></select></PageHeader>
    {query.loading ? <LoadingState /> : query.error ? <ErrorState message={query.error} onRetry={query.refetch} /> : <><div className="analytics-grid"><Panel title="Authorized vs. flagged activity" subtitle="Heartbeat volume by server receipt time"><ActivityChart timeline={data.timeline} hours={hours} /></Panel><Panel title="Activity classification"><ActivityBreakdown activity={data.activity} /></Panel><Panel title="Incidents by category" subtitle="Grouped detections created in the selected period"><DistributionChart values={data.categories} category /></Panel><Panel title="Alerts by severity" subtitle="All incident statuses included"><DistributionChart values={data.severities} /></Panel><Panel title="Incidents over time"><ActivityChart timeline={data.timeline} hours={hours} showIncidents /></Panel><Panel title="Device communication volume" subtitle="Most active identities in the selected period">{data.device_frequency.length ? <div className="frequency-list">{data.device_frequency.map((device, index) => <div key={device.device_id}><span className="frequency-rank mono">{String(index + 1).padStart(2, '0')}</span><span className="mono">{device.device_id}</span><strong>{device.messages.toLocaleString()}<small>messages</small></strong></div>)}</div> : <EmptyState compact icon={ChartNoAxesCombined} title="No device activity in this period" description="Communication volume appears after devices send heartbeats." />}</Panel></div><p className="page-note">Charts aggregate persisted SQLite records into {data.bucket_seconds / 60}-minute UTC buckets. Labels use your local timezone. The current bucket is partial.</p></>}</>
}

