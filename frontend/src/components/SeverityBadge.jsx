const tones = { CRITICAL: 'critical', HIGH: 'high', MEDIUM: 'medium', LOW: 'neutral', AUTHORIZED: 'success', UNAUTHORIZED: 'high', SUSPICIOUS: 'critical', ABNORMAL: 'medium', TRUSTED: 'success', UNTRUSTED: 'high', ONLINE: 'success', OFFLINE: 'neutral', OPEN: 'high', INVESTIGATING: 'info', RESOLVED: 'success', LLM: 'info', FALLBACK: 'neutral' }
export default function SeverityBadge({ value, label }) {
  const commandTones = { PENDING:'high',DELIVERED:'info',ACKNOWLEDGED:'success',FAILED:'critical',TIMED_OUT:'medium' }
  return <span className={`badge ${tones[value] || commandTones[value] || 'neutral'}`}><span className="badge-dot" />{label || String(value || '').replaceAll('_', ' ').toLowerCase()}</span>
}

