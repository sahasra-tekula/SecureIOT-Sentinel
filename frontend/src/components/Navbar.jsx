import { ChevronRight, LogIn, LogOut, Menu, Shield } from 'lucide-react'
import { useLocation } from 'react-router-dom'
import { useApp } from '../context/AppContext'
import { navigation } from './Sidebar'
export default function Navbar({ onMenu }) {
  const { pathname } = useLocation()
  const { connection, user, requestAdmin, signOut } = useApp()
  const title = navigation.find(item => item.to === pathname)?.label || (pathname === '/browser-client' ? 'Browser client' : 'Setup guide')
  return <header className="navbar"><div className="breadcrumb"><button className="icon-button mobile-menu" aria-label="Open navigation" onClick={onMenu}><Menu size={20} /></button><span className="breadcrumb-root">Workspace</span><ChevronRight size={14} /><span>{title}</span></div><div className="navbar-actions"><span className={`connection-state ${connection}`}><span className="small-dot" />{connection === 'connected' ? 'Live connection' : connection === 'connecting' ? 'Connecting' : 'Reconnecting'}</span><span className="nav-divider" /><button className="account-button" onClick={() => user ? signOut() : requestAdmin()}><span className="avatar"><Shield size={16} /></span><span>{user || 'Read-only'}<small>{user ? 'Administrator' : 'Sign in to manage'}</small></span>{user ? <LogOut size={15} /> : <LogIn size={15} />}</button></div></header>
}

