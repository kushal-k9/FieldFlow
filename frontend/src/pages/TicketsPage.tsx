import { ClipboardList, Plus, Search } from 'lucide-react'
import { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router'

import { PriorityBadge, StatusBadge } from '../components/Badges'
import { Button } from '../components/Button'
import { EmptyState, ErrorNote, PageHeader, Pagination, Spinner } from '../components/Common'
import { NewTicketModal } from '../components/NewTicketModal'
import { useApi } from '../hooks/useApi'
import { useDebounced } from '../hooks/useDebounced'
import { ticketService } from '../services/resources'
import type { TicketPriority, TicketStatus } from '../types'
import { PRIORITY_LABELS, STATUS_LABELS, TICKET_PRIORITIES, TICKET_STATUSES, timeAgo } from '../utils/format'

export default function TicketsPage() {
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [search, setSearch] = useState(params.get('search') ?? '')
  const [status, setStatus] = useState<TicketStatus | ''>((params.get('status') as TicketStatus) ?? '')
  const [priority, setPriority] = useState<TicketPriority | ''>('')
  const [page, setPage] = useState(1)
  const [creating, setCreating] = useState(false)
  const debouncedSearch = useDebounced(search)

  const tickets = useApi(
    () => ticketService.list({ page, size: 15, search: debouncedSearch, status, priority }),
    [page, debouncedSearch, status, priority],
  )

  const filter = <T,>(setter: (v: T) => void) => (value: T) => {
    setter(value)
    setPage(1)
  }

  return (
    <div className="animate-rise">
      <PageHeader eyebrow="Maintenance" title="Tickets">
        <Button onClick={() => setCreating(true)} variant="outline">
          <Plus className="size-4" /> New ticket
        </Button>
      </PageHeader>

      <div className="card overflow-hidden">
        <div className="flex flex-wrap items-center gap-2 border-b border-line p-3 sm:p-4">
          <label className="relative min-w-[220px] flex-1">
            <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted" />
            <input
              className="field pl-9"
              placeholder="Search number, title, equipment…"
              value={search}
              onChange={(e) => filter(setSearch)(e.target.value)}
            />
          </label>
          <select className="field w-auto" value={status} onChange={(e) => filter(setStatus)(e.target.value as TicketStatus | '')} aria-label="Status">
            <option value="">Any status</option>
            {TICKET_STATUSES.map((s) => (
              <option key={s} value={s}>{STATUS_LABELS[s]}</option>
            ))}
          </select>
          <select className="field w-auto" value={priority} onChange={(e) => filter(setPriority)(e.target.value as TicketPriority | '')} aria-label="Priority">
            <option value="">Any priority</option>
            {TICKET_PRIORITIES.map((p) => (
              <option key={p} value={p}>{PRIORITY_LABELS[p]}</option>
            ))}
          </select>
        </div>

        <ErrorNote message={tickets.error} />
        {tickets.loading && !tickets.data && <Spinner label="Loading tickets" />}

        {tickets.data && tickets.data.items.length === 0 && (
          <EmptyState icon={<ClipboardList className="size-5" />} title="No tickets match">
            Try clearing a filter, or report something new from the voice assistant.
          </EmptyState>
        )}

        {tickets.data && tickets.data.items.length > 0 && (
          <div className={`overflow-x-auto transition-opacity ${tickets.loading ? 'opacity-60' : ''}`}>
            <table className="w-full min-w-[760px] text-sm">
              <thead>
                <tr className="text-left text-xs text-muted">
                  <th className="px-5 py-2.5 font-medium">Ticket</th>
                  <th className="px-3 py-2.5 font-medium">Issue</th>
                  <th className="px-3 py-2.5 font-medium">Priority</th>
                  <th className="px-3 py-2.5 font-medium">Status</th>
                  <th className="px-5 py-2.5 text-right font-medium">Reported</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line border-t border-line">
                {tickets.data.items.map((t) => (
                  <tr
                    key={t.id}
                    onClick={() => navigate(`/tickets/${t.id}`)}
                    className="cursor-pointer transition hover:bg-paper"
                  >
                    <td className="px-5 py-3 align-top">
                      <span className="code-tag">{t.ticket_number}</span>
                    </td>
                    <td className="max-w-md px-3 py-3">
                      <p className="truncate font-medium">{t.title}</p>
                      <p className="truncate text-xs text-muted">
                        <span className="font-mono">{t.equipment.equipment_code}</span> · {t.location ?? t.equipment.name}
                      </p>
                    </td>
                    <td className="px-3 py-3"><PriorityBadge priority={t.priority} /></td>
                    <td className="px-3 py-3"><StatusBadge status={t.status} /></td>
                    <td className="px-5 py-3 text-right text-xs whitespace-nowrap text-muted">
                      {timeAgo(t.created_at)}
                      <br />
                      <span className="text-ink-soft">{t.creator.full_name}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {tickets.data && <Pagination page={tickets.data.page} pages={tickets.data.pages} total={tickets.data.total} onChange={setPage} />}
      </div>

      {creating && (
        <NewTicketModal
          open
          onClose={() => setCreating(false)}
          onCreated={(t) => navigate(`/tickets/${t.id}`)}
        />
      )}
    </div>
  )
}
