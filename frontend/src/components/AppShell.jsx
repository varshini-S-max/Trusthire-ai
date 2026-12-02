import { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { Building2, History, Info, LayoutDashboard, LogOut, Menu, ScanSearch, Settings, X } from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'
import ThemeToggle from './ThemeToggle.jsx'
import { Logo } from './ui.jsx'

const NAV = [
  ['/dashboard', LayoutDashboard, 'Dashboard'],
  ['/scan', ScanSearch, 'Scan a document'],
  ['/company', Building2, 'Company check'],
  ['/history', History, 'Scan history'],
  ['/settings', Settings, 'Settings'],
  ['/about', Info, 'About'],
]

function Sidebar({ onNavigate }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  return (
    <div className="flex h-full flex-col">
      <div className="px-5 py-5"><Logo /></div>
      <nav className="flex-1 space-y-1 px-3" aria-label="Main">
        {NAV.map(([to, Icon, label]) => (
          <NavLink key={to} to={to} onClick={onNavigate}
            className={({ isActive }) => `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${isActive ? 'bg-accent/15 text-accent' : 'text-muted hover:bg-raised hover:text-ink'}`}>
            <Icon size={18} /> {label}
          </NavLink>
        ))}
      </nav>
      <div className="m-3 rounded-xl border border-line bg-raised/60 p-3">
        <div className="truncate text-sm font-semibold">{user?.name}</div>
        <div className="truncate text-xs text-muted">{user?.email}</div>
        <button onClick={() => { logout(); navigate('/') }} className="mt-2 flex items-center gap-1.5 text-xs font-medium text-muted hover:text-high">
          <LogOut size={14} /> Sign out
        </button>
      </div>
    </div>
  )
}

export default function AppShell() {
  const [open, setOpen] = useState(false)
  const { pathname } = useLocation()
  useEffect(() => { setOpen(false); window.scrollTo(0, 0) }, [pathname])

  return (
    <div className="min-h-screen lg:pl-64">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 border-r border-line bg-surface lg:block"><Sidebar /></aside>

      {open && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="absolute inset-0 bg-ink/40" onClick={() => setOpen(false)} />
          <aside className="absolute inset-y-0 left-0 w-72 max-w-[85%] animate-slide bg-surface shadow-card">
            <button className="absolute right-3 top-4 rounded-lg p-1.5 text-muted hover:bg-raised" onClick={() => setOpen(false)} aria-label="Close menu"><X size={20} /></button>
            <Sidebar onNavigate={() => setOpen(false)} />
          </aside>
        </div>
      )}

      <header className="app-bar sticky top-0 z-20 flex items-center justify-between gap-3 border-b border-line bg-bg/85 px-4 py-3 backdrop-blur sm:px-6">
        <button className="rounded-lg p-2 text-ink hover:bg-raised lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu"><Menu size={20} /></button>
        <div className="lg:hidden"><Logo className="text-base" /></div>
        <div className="ml-auto"><ThemeToggle /></div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6 sm:py-8"><Outlet /></main>
    </div>
  )
}
