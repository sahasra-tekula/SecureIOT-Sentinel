export default function StatCard({ label, value, detail, icon: Icon, tone = '' }) {
  return <div className="stat"><div className="stat-label">{label}<Icon size={16} strokeWidth={1.6} /></div><strong className={tone}>{Number(value || 0).toLocaleString()}</strong><span className="stat-detail">{detail}</span></div>
}

