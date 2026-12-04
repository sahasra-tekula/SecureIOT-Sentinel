import { useEffect, useRef } from 'react'
import { Route, Routes, useLocation, Link } from 'react-router-dom'
import { AlertTriangle } from 'lucide-react'
import Sidebar from './components/Sidebar'
import Navbar from './components/Navbar'
import AuthDialog from './components/AuthDialog'
import { EmptyState, Toast } from './components/Common'
import { useApp } from './context/AppContext'
import Dashboard from './pages/Dashboard'
import Devices from './pages/Devices'
import Monitoring from './pages/Monitoring'
import Alerts from './pages/Alerts'
import AIIntelligence from './pages/AIIntelligence'
import Analytics from './pages/Analytics'
import Setup from './pages/Setup'
import SimulationLab from './pages/SimulationLab'
import BrowserClient from './pages/BrowserClient'
import Topology from './pages/Topology'

export default function App() {
  const mobileNav = useRef(null)
  const { pathname } = useLocation()
  const { toast, connection } = useApp()
  useEffect(() => { window.scrollTo(0, 0); document.title = `SecureIoT Sentinel · ${pathname === '/' ? 'Overview' : pathname.slice(1).replace(/^./, c => c.toUpperCase())}` }, [pathname])
  return <><a className="skip-link" href="#main-content">Skip to content</a><aside className="sidebar"><Sidebar /></aside><dialog className="mobile-nav-dialog" ref={mobileNav} aria-label="Navigation"><Sidebar onNavigate={() => mobileNav.current.close()} /></dialog><div className="app-body"><Navbar onMenu={() => mobileNav.current.showModal()} />{connection === 'disconnected' && <div className="connection-warning" role="status"><AlertTriangle size={15} />Live updates are disconnected. Displayed data may be out of date. Reconnecting automatically.</div>}<main id="main-content" className="main-content"><Routes><Route path="/" element={<Dashboard />} /><Route path="/devices" element={<Devices />} /><Route path="/monitoring" element={<Monitoring />} /><Route path="/alerts" element={<Alerts />} /><Route path="/intelligence" element={<AIIntelligence />} /><Route path="/analytics" element={<Analytics />} /><Route path="/simulation-lab" element={<SimulationLab />} /><Route path="/topology" element={<Topology />} /><Route path="/browser-client" element={<BrowserClient />} /><Route path="/setup" element={<Setup />} /><Route path="*" element={<EmptyState title="Page not found" description="This route is not part of the security console." action={<Link className="button" to="/">Return to overview</Link>} />} /></Routes></main></div><AuthDialog /><Toast toast={toast} /></>
}
