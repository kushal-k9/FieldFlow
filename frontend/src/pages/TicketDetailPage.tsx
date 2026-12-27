import { ArrowLeft, Bot, MessageSquareText, Sparkles } from 'lucide-react'
import { useState } from 'react'
import { Link, useParams } from 'react-router'

import { PriorityBadge, StatusBadge } from '../components/Badges'
import { Button } from '../components/Button'
import { ErrorNote, Spinner } from '../components/Common'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { ticketService } from '../services/resources'
import type { TicketStatus } from '../types'
import { getErrorMessage } from '../utils/errors'
import { formatDateTime, STATUS_LABELS, TICKET_STATUSES, titleCase } from '../utils/format'
import { isManager } from '../utils/permissions'

export default function TicketDetailPage() {
  const { id } = useParams()
  const { user } = useAuth()
  const ticket = useApi(() => ticketService.get(Number(id)), [id])
  const [saving, setSaving] = useState<TicketStatus | null>(null)
  const [error, setError] = useState('')

  if (ticket.loading && !ticket.data) return <Spinner label="Loading ticket" />
  if (!ticket.data) return <ErrorNote message={ticket.error || 'Ticket not found'} />
  const t = ticket.data

  const canEdit = isManager(user) || t.creator.id === user?.id
  const allowedStatuses = TICKET_STATUSES.filter((s) => s !== 'closed' || isManager(user))

  const changeStatus = async (status: TicketStatus) => {
    setSaving(status)
    setError('')
    try {
      ticket.setData(await ticketService.update(t.id, { status }))
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSaving(null)
    }
  }

  const facts: [string, React.ReactNode][] = [
    ['Equipment', <Link to={`/equipment/${t.equipment.id}`} className="hover:underline"><span className="font-mono">{t.equipment.equipment_code}</span> · {t.equipment.name}</Link>],
    ['Location', t.location ?? '—'],
    ['Issue type', titleCase(t.issue_category)],
    ['Reported by', t.creator.full_name],
    ['Reported', formatDateTime(t.created_at)],
    ['Last update', formatDateTime(t.updated_at)],
  ]

  return (
    <div className="animate-rise">
      <Link to="/tickets" className="mb-5 inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink">
        <ArrowLeft className="size-4" /> Tickets
      </Link>

      <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <div className="mb-2 flex flex-wrap items-center gap-2">
            <span className="code-tag">{t.ticket_number}</span>
            <PriorityBadge priority={t.priority} />
            <StatusBadge status={t.status} />
          </div>
          <h1 className="text-[26px] leading-tight font-semibold tracking-tight">{t.title}</h1>
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-[1fr_320px]">
        <div className="space-y-5">
          <section className="card p-6">
            <p className="label-caps mb-3">Reported problem</p>
            <p className="leading-relaxed whitespace-pre-wrap">{t.description}</p>
          </section>

          {t.ai_generated_summary && (
            <section className="rounded-xl border border-dashed border-line-strong bg-paper p-6">
              <p className="mb-3 flex items-center gap-1.5 text-[11px] font-semibold tracking-[0.08em] text-muted uppercase">
                <Sparkles className="size-3.5" /> AI assessment · not verified by a person
              </p>
              <p className="text-[15px] leading-relaxed text-ink-soft">{t.ai_generated_summary}</p>
            </section>
          )}

          {t.conversation_id && (
            <Link
              to={`/assistant?c=${t.conversation_id}`}
              className="card flex items-center gap-3 p-4 text-sm transition hover:border-ink"
            >
              <MessageSquareText className="size-4 text-muted" />
              <span className="flex-1">Created from a voice conversation</span>
              <Bot className="size-4 text-muted" />
            </Link>
          )}
        </div>

        <aside className="space-y-5">
          <section className="card p-5">
            <p className="label-caps mb-3">Update status</p>
            {canEdit ? (
              <div className="grid grid-cols-2 gap-2">
                {allowedStatuses.map((s) => (
                  <Button
                    key={s}
                    size="sm"
                    variant={t.status === s ? 'primary' : 'outline'}
                    disabled={t.status === s || saving !== null}
                    className={t.status === s ? 'disabled:cursor-default disabled:opacity-100' : ''}
                    loading={saving === s}
                    onClick={() => changeStatus(s)}
                  >
                    {STATUS_LABELS[s]}
                  </Button>
                ))}
              </div>
            ) : (
              <p className="text-sm text-muted">Only the reporter or a supervisor can change this ticket.</p>
            )}
            {!isManager(user) && canEdit && <p className="mt-3 text-xs text-muted">A supervisor closes tickets after review.</p>}
            <div className="mt-3">
              <ErrorNote message={error} />
            </div>
          </section>

          <section className="card divide-y divide-line">
            {facts.map(([label, value]) => (
              <div key={label} className="flex justify-between gap-4 px-5 py-3 text-sm">
                <span className="text-muted">{label}</span>
                <span className="text-right">{value}</span>
              </div>
            ))}
          </section>
        </aside>
      </div>
    </div>
  )
}
