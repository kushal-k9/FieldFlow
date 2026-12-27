import { AlertTriangle, ArrowRight, CheckCircle2, ClipboardList, Mic, Wrench } from 'lucide-react'
import type { ReactNode } from 'react'
import { Link } from 'react-router'

import { PriorityBadge, StatusBadge } from '../components/Badges'
import { BarList, ColumnChart } from '../components/charts'
import { EmptyState, ErrorNote, PageHeader, Spinner } from '../components/Common'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { dashboardService } from '../services/resources'
import { greeting, PRIORITY_LABELS, STATUS_LABELS, timeAgo, titleCase, TICKET_PRIORITIES, TICKET_STATUSES } from '../utils/format'

function StatTile({ label, value, note, icon, tone = 'plain' }: { label: string; value: number; note: string; icon: ReactNode; tone?: 'plain' | 'alert' }) {
  return (
    <div className={`card p-5 ${tone === 'alert' && value > 0 ? 'border-orange-200 bg-accent-wash' : ''}`}>
      <div className="flex items-center justify-between">
        <p className="label-caps">{label}</p>
        <span className={tone === 'alert' && value > 0 ? 'text-accent' : 'text-muted'}>{icon}</span>
      </div>
      <p className="mt-3 font-mono text-[34px] leading-none font-medium tracking-tight tabular-nums">{value}</p>
      <p className="mt-2 text-xs text-muted">{note}</p>
    </div>
  )
}

const shortDay = (iso: string) => new Date(iso + 'T00:00:00').toLocaleDateString('en-GB', { day: 'numeric', month: 'numeric' })
const longDay = (iso: string) => new Date(iso + 'T00:00:00').toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' })

export default function DashboardPage() {
  const { user } = useAuth()
  const stats = useApi(dashboardService.stats)
  const summary = useApi(dashboardService.summary)
  const recent = useApi(dashboardService.recent)

  const today = new Date().toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long' })

  return (
    <div className="animate-rise">
      <PageHeader eyebrow={today} title={`${greeting()}, ${user?.full_name.split(' ')[0]}`}>
        <Link
          to="/assistant"
          className="inline-flex h-10 items-center gap-2 rounded-lg bg-accent px-4 text-sm font-medium text-white transition hover:bg-accent-dark"
        >
          <Mic className="size-4" /> Report an issue
        </Link>
      </PageHeader>

      <ErrorNote message={stats.error} />

      {stats.data && (
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          <StatTile label="Open work" value={stats.data.open_tickets} note={`${stats.data.total_tickets} tickets all time`} icon={<ClipboardList className="size-4" />} />
          <StatTile label="High priority" value={stats.data.high_priority_open} note="High or critical, still open" icon={<AlertTriangle className="size-4" />} tone="alert" />
          <StatTile label="Resolved · 7 days" value={stats.data.resolved_last_7_days} note="Resolved or closed this week" icon={<CheckCircle2 className="size-4" />} />
          <StatTile
            label="Equipment"
            value={stats.data.total_equipment}
            note={`${stats.data.equipment_needing_attention} not fully operational`}
            icon={<Wrench className="size-4" />}
          />
        </div>
      )}
      {stats.loading && !stats.data && <Spinner />}

      <div className="mt-5 grid gap-5 xl:grid-cols-[1.6fr_1fr]">
        <section className="card p-5 sm:p-6">
          <div className="mb-5">
            <h2 className="font-semibold">Maintenance activity</h2>
            <p className="text-xs text-muted">Tickets created and resolved per day, last 14 days</p>
          </div>
          {summary.data ? (
            <ColumnChart
              data={summary.data.daily}
              xKey="day"
              series={[
                { key: 'created', label: 'Created', color: 'var(--color-series-1)' },
                { key: 'resolved', label: 'Resolved', color: 'var(--color-series-2)' },
              ]}
              formatX={shortDay}
              formatTooltip={longDay}
            />
          ) : (
            <Spinner />
          )}
        </section>

        <section className="card grid gap-6 p-5 sm:p-6">
          <div>
            <h2 className="mb-4 font-semibold">By status</h2>
            {stats.data && (
              <BarList rows={TICKET_STATUSES.map((s) => ({ label: STATUS_LABELS[s], value: stats.data!.tickets_by_status[s] }))} />
            )}
          </div>
          <div className="border-t border-dashed border-line pt-5">
            <h2 className="mb-4 font-semibold">By priority</h2>
            {stats.data && (
              <BarList
                color="var(--color-accent)"
                rows={TICKET_PRIORITIES.slice().reverse().map((p) => ({ label: PRIORITY_LABELS[p], value: stats.data!.tickets_by_priority[p] }))}
              />
            )}
          </div>
        </section>
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-[1.6fr_1fr]">
        <section className="card overflow-hidden">
          <div className="flex items-center justify-between px-5 py-4 sm:px-6">
            <h2 className="font-semibold">Latest tickets</h2>
            <Link to="/tickets" className="flex items-center gap-1 text-sm text-muted hover:text-ink">
              All tickets <ArrowRight className="size-3.5" />
            </Link>
          </div>
          {recent.data?.length === 0 && (
            <EmptyState icon={<ClipboardList className="size-5" />} title="No tickets yet">
              Use the voice assistant to report the first issue.
            </EmptyState>
          )}
          <ul className="divide-y divide-line border-t border-line">
            {recent.data?.map((ticket) => (
              <li key={ticket.id}>
                <Link to={`/tickets/${ticket.id}`} className="flex items-center gap-4 px-5 py-3.5 transition hover:bg-paper sm:px-6">
                  <span className="code-tag hidden sm:inline">{ticket.ticket_number}</span>
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-sm font-medium">{ticket.title}</span>
                    <span className="text-xs text-muted">
                      {ticket.equipment.equipment_code} · {timeAgo(ticket.created_at)}
                    </span>
                  </span>
                  <PriorityBadge priority={ticket.priority} />
                  <StatusBadge status={ticket.status} />
                </Link>
              </li>
            ))}
          </ul>
        </section>

        <section className="card p-5 sm:p-6">
          <h2 className="font-semibold">Most reported equipment</h2>
          <p className="mb-4 text-xs text-muted">Ticket count, all time</p>
          {summary.data && summary.data.top_equipment.length > 0 ? (
            <BarList color="var(--color-series-1)" rows={summary.data.top_equipment.map((e) => ({ label: e.label, value: e.count }))} />
          ) : (
            <p className="text-sm text-muted">Nothing reported yet.</p>
          )}
          {summary.data && summary.data.by_category.length > 0 && (
            <div className="mt-6 border-t border-dashed border-line pt-5">
              <p className="label-caps mb-3">Issue types</p>
              <div className="flex flex-wrap gap-2">
                {summary.data.by_category.map((c) => (
                  <span key={c.label} className="rounded-full border border-line px-2.5 py-1 text-xs text-ink-soft">
                    {titleCase(c.label)} <span className="font-mono text-muted">{c.count}</span>
                  </span>
                ))}
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  )
}
