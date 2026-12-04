import { Activity, ArrowUpRight, BrainCircuit, ChartNoAxesCombined, CircleHelp, Cpu, LayoutDashboard, LockKeyhole, Radio, ShieldCheck, ShieldAlert, X, FlaskConical, Network } from 'lucide-react'
import { NavLink } from 'react-router-dom'
import { useApp } from '../context/AppContext'
export const navigation = [
  { to: '/', label: 'Overview', icon: LayoutDashboard },
  { to: '/devices', label: 'Devices', icon: Cpu },
  { to: '/monitoring', label: 'Live monitoring', icon: Radio },
  { to: '/alerts', label: 'Security alerts', icon: ShieldAlert },
  { to: '/intelligence', label: 'AI intelligence', icon: BrainCircuit },
  { to: '/analytics', label: 'Analytics', icon: ChartNoAxesCombined },
  { to: '/simulation-lab', label: 'Simulation Lab', icon: FlaskConical },
  { to: '/topology', label: 'Network Topology', icon: Network },
]
export default function Sidebar({ onNavigate }) {
  const { statsQuery, connection } = useApp()
  const stats = statsQuery.data
  return <div className="sidebar-content"><NavLink className="brand" to="/" onClick={onNavigate}><span className="brand-mark"><ShieldCheck size={25} /></span><span><strong>Sentinel<span className="brand-period">.</span></strong><small>SecureIoT platform</small></span></NavLink>
    {onNavigate && <button className="mobile-close icon-button" aria-label="Close navigation" onClick={onNavigate}><X size={20} /></button>}
    <div className="nav-label">Workspace</div><nav aria-label="Main navigation">{navigation.map(({ to, label, icon: Icon }) => <NavLink key={to} to={to} end={to === '/'} onClick={onNavigate} className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}><Icon size={19} strokeWidth={1.7} /><span>{label}</span>{to === '/alerts' && !!stats?.open_incidents && <span className="nav-count">{stats.open_incidents}</span>}{to === '/intelligence' && <span className="ai-tag">AI</span>}</NavLink>)}</nav>
    <div className="sidebar-bottom"><div className="engine-status"><div><Activity size={17} /><strong>Detection engine</strong><span className={`small-dot ${connection === 'connected' ? 'green' : ''}`} /></div><p>{connection === 'connected' ? 'Listening for device activity' : 'Connecting to the service'}</p><span className="engine-rule"><LockKeyhole size={12} /> Deterministic rules active</span></div>
    <NavLink className="nav-item help-link" to="/setup" onClick={onNavigate}><CircleHelp size={18} /><span>Setup & documentation</span><ArrowUpRight size={14} /></NavLink><div className="environment"><span className="small-dot cyan" />{stats?.environment_label || 'Local environment'}<span>v1.0</span></div></div></div>
}

