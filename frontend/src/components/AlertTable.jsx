import { ArrowUpRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import SeverityBadge from './SeverityBadge'
import { categoryLabel, formatDate, fullDate, incidentCode, SourceLabel } from './Common'
export default function AlertTable({ alerts, compact = false }) {
  return <div className="table-scroll"><table><thead><tr><th>Incident / device</th><th>Threat category</th><th>Severity</th>{!compact && <th>Status</th>}<th>Detected</th><th><span className="sr-only">Details</span></th></tr></thead><tbody>{alerts.map(alert => <tr key={alert.alert_id} className={alert.severity === 'CRITICAL' ? 'critical-row' : ''}><td><Link className="table-link mono" to={`/intelligence?incident=${alert.incident_id}`}>{incidentCode(alert.incident_id)}</Link><span className="cell-secondary mono">{alert.device_id}</span></td><td>{categoryLabel(alert.category)}<span className="cell-secondary"><SourceLabel source={alert.source} /></span></td><td><SeverityBadge value={alert.severity} /></td>{!compact && <td><SeverityBadge value={alert.status} /></td>}<td className="mono muted" title={fullDate(alert.opened_at)}>{formatDate(alert.opened_at)}</td><td><Link className="icon-button" aria-label={`Inspect ${incidentCode(alert.incident_id)}`} to={`/intelligence?incident=${alert.incident_id}`}><ArrowUpRight size={16} /></Link></td></tr>)}</tbody></table></div>
}

