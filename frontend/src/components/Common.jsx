import { AlertCircle, ArrowRight, Check, ChevronLeft, ChevronRight, Search, ShieldCheck } from 'lucide-react'
import { Link } from 'react-router-dom'

export const categoryLabel = value => ({ UNAUTHORIZED_DEVICE: 'Unregistered device', MAC_MISMATCH: 'Identity mismatch', ABNORMAL_COMMUNICATION: 'Abnormal communication' }[value] || value)
export const titleCase = value => String(value || '').toLowerCase().replaceAll('_', ' ').replace(/\b\w/g, c => c.toUpperCase())
export const incidentCode = id => `INC-${String(id).padStart(4, '0')}`
export const formatTime = value => value ? new Date(value).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false }) : 'Never seen'
export const formatDate = value => value ? new Date(value).toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false }) : 'Not yet'
export const fullDate = value => value ? new Date(value).toISOString() : 'Not available'

export function PageHeader({ title, description, children }) {
  return <div className="page-heading"><div><h1>{title}</h1><p>{description}</p></div><div className="heading-actions">{children}</div></div>
}
export function Panel({ title, subtitle, action, children, className = '' }) {
  return <section className={`panel ${className}`}><div className="panel-heading"><div><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</div>{action}</div>{children}</section>
}
export function EmptyState({ icon: Icon = ShieldCheck, title, description, action, compact = false }) {
  return <div className={`empty-state ${compact ? 'compact' : ''}`}><span className="empty-icon"><Icon size={24} strokeWidth={1.4} /></span><h3>{title}</h3><p>{description}</p>{action}</div>
}
export function ErrorState({ message, onRetry }) {
  return <div className="error-state" role="alert"><AlertCircle size={18} /><span>{message}</span>{onRetry && <button className="text-button" onClick={onRetry}>Retry</button>}</div>
}
export function LoadingState() { return <div className="skeleton-group" aria-label="Loading monitoring data" aria-busy="true"><div className="skeleton" /><div className="skeleton" /><div className="skeleton" /></div> }
export function SourceLabel({ source }) { return source === 'CONTROLLED_TEST' ? <span className="source-label">Controlled test</span> : <span className="muted">Device reported</span> }
export function SearchField({ value, onChange, placeholder = 'Search devices…' }) {
  return <div className="search-field"><Search size={16} /><input type="search" aria-label={placeholder} placeholder={placeholder} value={value} onChange={event => onChange(event.target.value)} /></div>
}
export function Pagination({ total, offset, onChange, limit = 25 }) {
  return <div className="pagination"><span>{total ? `${offset + 1}–${Math.min(offset + limit, total)} of ${total}` : '0 results'}</span><div><button className="icon-button" aria-label="Previous page" disabled={!offset} onClick={() => onChange(Math.max(0, offset - limit))}><ChevronLeft size={17} /></button><button className="icon-button" aria-label="Next page" disabled={offset + limit >= total} onClick={() => onChange(offset + limit)}><ChevronRight size={17} /></button></div></div>
}
export function RouteLink({ to, children }) { return <Link className="text-link" to={to}>{children}<ArrowRight size={14} /></Link> }
export function Toast({ toast }) { return toast && <div className={`toast ${toast.tone}`} role="status">{toast.tone === 'error' ? <AlertCircle size={17} /> : <Check size={17} />}{toast.message}</div> }

