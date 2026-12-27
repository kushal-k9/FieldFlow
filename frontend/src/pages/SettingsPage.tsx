import { LogOut, ShieldCheck } from 'lucide-react'

import { Button } from '../components/Button'
import { PageHeader } from '../components/Common'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { api } from '../services/api'
import { formatDate } from '../utils/format'

const ROLE_NOTES: Record<string, string> = {
  technician: 'Report issues, create tickets and update the ones you raised.',
  supervisor: 'Everything a technician can do, plus manage equipment, guides and close tickets.',
  admin: 'Full access, including user management.',
}

export default function SettingsPage() {
  const { user, logout } = useAuth()
  const health = useApi(() => api.get<{ ai_configured: boolean; tts_provider: string }>('/health').then((r) => r.data))

  if (!user) return null
  const rows: [string, string][] = [
    ['Name', user.full_name],
    ['Email', user.email],
    ['Role', user.role],
    ['Member since', formatDate(user.created_at)],
  ]

  return (
    <div className="max-w-2xl animate-rise">
      <PageHeader eyebrow="Account" title="Settings" />

      <section className="card mb-5">
        <div className="flex items-center gap-4 border-b border-line p-5">
          <span className="flex size-12 items-center justify-center rounded-full bg-night font-semibold text-paper">
            {user.full_name.split(' ').map((p) => p[0]).slice(0, 2).join('')}
          </span>
          <div>
            <p className="font-semibold">{user.full_name}</p>
            <p className="text-sm text-muted">{user.email}</p>
          </div>
        </div>
        <dl className="divide-y divide-line">
          {rows.map(([label, value]) => (
            <div key={label} className="flex justify-between px-5 py-3 text-sm">
              <dt className="text-muted">{label}</dt>
              <dd className="capitalize">{value}</dd>
            </div>
          ))}
        </dl>
        <p className="flex gap-2 border-t border-line bg-paper px-5 py-3 text-xs text-muted">
          <ShieldCheck className="size-4 shrink-0" /> {ROLE_NOTES[user.role]}
        </p>
      </section>

      <section className="card mb-5 p-5">
        <p className="label-caps mb-3">Voice services</p>
        <ul className="space-y-2 text-sm">
          <li className="flex justify-between">
            <span className="text-muted">Speech recognition & assistant (Groq)</span>
            <span>{health.data ? (health.data.ai_configured ? 'Connected' : 'Not configured') : '…'}</span>
          </li>
          <li className="flex justify-between">
            <span className="text-muted">Voice replies</span>
            <span>{health.data ? (health.data.tts_provider === 'kokoro' ? 'Kokoro (browser fallback)' : 'Browser voice') : '…'}</span>
          </li>
        </ul>
      </section>

      <Button variant="outline" onClick={logout}>
        <LogOut className="size-4" /> Sign out
      </Button>
    </div>
  )
}
