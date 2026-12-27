import { BookOpen, Gauge, LogOut, Menu, Mic, Settings, Ticket, Wrench, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router'

import { Logo } from '../components/Logo'
import { useAuth } from '../hooks/useAuth'

const NAV = [
  { to: '/', label: 'Overview', icon: Gauge },
  { to: '/assistant', label: 'Voice assistant', icon: Mic, highlight: true },
  { to: '/tickets', label: 'Tickets', icon: Ticket },
  { to: '/equipment', label: 'Equipment', icon: Wrench },
  { to: '/knowledge', label: 'Knowledge base', icon: BookOpen },
]

function initials(name = '') {
  return name
    .split(' ')
    .map((part) => part[0])
    .slice(0, 2)
    .join('')
    .toUpperCase()
}

function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  const { user, logout } = useAuth()

  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `group flex items-center gap-3 rounded-lg px-3 py-2 text-[14px] transition ${
      isActive ? 'bg-night-soft text-paper' : 'text-stone-400 hover:bg-night-soft/60 hover:text-paper'
    }`

  return (
    <div className="flex h-full flex-col bg-night">
      <div className="px-5 pt-6 pb-8">
        <Logo dark />
      </div>

      <p className="px-6 pb-2 text-[10px] font-semibold tracking-[0.12em] text-stone-500 uppercase">Workspace</p>
      <nav className="space-y-0.5 px-3">
        {NAV.map(({ to, label, icon: Icon, highlight }) => (
          <NavLink key={to} to={to} end={to === '/'} className={linkClass} onClick={onNavigate}>
            <Icon className="size-[18px]" strokeWidth={1.75} />
            <span className="flex-1">{label}</span>
            {highlight && <span className="size-1.5 rounded-full bg-accent" title="Main feature" />}
          </NavLink>
        ))}
      </nav>

      <div className="mt-auto space-y-0.5 px-3 pb-3">
        <NavLink to="/settings" className={linkClass} onClick={onNavigate}>
          <Settings className="size-[18px]" strokeWidth={1.75} />
          Settings
        </NavLink>
      </div>

      <div className="flex items-center gap-3 border-t border-white/5 px-5 py-4">
        <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-stone-700 text-xs font-semibold text-paper">
          {initials(user?.full_name)}
        </span>
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm text-paper">{user?.full_name}</p>
          <p className="text-xs text-stone-500 capitalize">{user?.role}</p>
        </div>
        <button onClick={logout} className="rounded-md p-1.5 text-stone-500 hover:bg-night-soft hover:text-paper" title="Log out">
          <LogOut className="size-4" />
        </button>
      </div>
    </div>
  )
}

/** Dark sidebar (drawer on small screens) + paper content area for every logged-in page. */
export function AppLayout() {
  const [drawerOpen, setDrawerOpen] = useState(false)
  const location = useLocation()

  useEffect(() => setDrawerOpen(false), [location.pathname])

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[248px_1fr]">
      <aside className="sticky top-0 hidden h-screen lg:block">
        <Sidebar />
      </aside>

      {/* Mobile top bar */}
      <header className="sticky top-0 z-30 flex items-center justify-between border-b border-line bg-paper/95 px-4 py-3 backdrop-blur lg:hidden">
        <Logo />
        <button onClick={() => setDrawerOpen(true)} className="rounded-md p-2 hover:bg-paper-dark" aria-label="Open menu">
          <Menu className="size-5" />
        </button>
      </header>

      {drawerOpen && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="absolute inset-0 bg-ink/50" onClick={() => setDrawerOpen(false)} />
          <div className="absolute inset-y-0 left-0 w-72 animate-rise">
            <Sidebar onNavigate={() => setDrawerOpen(false)} />
            <button
              onClick={() => setDrawerOpen(false)}
              className="absolute top-5 right-3 rounded-md p-1.5 text-stone-400 hover:text-paper"
              aria-label="Close menu"
            >
              <X className="size-5" />
            </button>
          </div>
        </div>
      )}

      <main className="mx-auto w-full max-w-[1240px] px-4 py-6 sm:px-8 lg:py-9">
        <Outlet />
      </main>
    </div>
  )
}
