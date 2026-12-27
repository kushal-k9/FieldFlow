import { ArrowLeft, ClipboardList, MapPin, Plus } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'

import { EquipmentStatusBadge, PriorityBadge, StatusBadge } from '../components/Badges'
import { Button } from '../components/Button'
import { EmptyState, ErrorNote, Pagination, Spinner } from '../components/Common'
import { NewTicketModal } from '../components/NewTicketModal'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { equipmentService, ticketService } from '../services/resources'
import type { EquipmentStatus } from '../types'
import { getErrorMessage } from '../utils/errors'
import { EQUIPMENT_STATUS_LABELS, formatDate, timeAgo, titleCase } from '../utils/format'
import { isManager } from '../utils/permissions'

export default function EquipmentDetailPage() {
  const { id } = useParams()
  const equipmentId = Number(id)
  const navigate = useNavigate()
  const { user } = useAuth()
  const [page, setPage] = useState(1)
  const [reporting, setReporting] = useState(false)
  const [error, setError] = useState('')

  const equipment = useApi(() => equipmentService.get(equipmentId), [equipmentId])
  const history = useApi(() => ticketService.list({ equipment_id: equipmentId, page, size: 8 }), [equipmentId, page])

  if (equipment.loading && !equipment.data) return <Spinner label="Loading equipment" />
  if (!equipment.data) return <ErrorNote message={equipment.error || 'Equipment not found'} />
  const e = equipment.data

  const changeStatus = async (status: EquipmentStatus) => {
    setError('')
    try {
      equipment.setData(await equipmentService.update(e.id, { status }))
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  return (
    <div className="animate-rise">
      <Link to="/equipment" className="mb-5 inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink">
        <ArrowLeft className="size-4" /> Equipment
      </Link>

      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="mb-2 flex items-center gap-3">
            <span className="code-tag">{e.equipment_code}</span>
            <EquipmentStatusBadge status={e.status} />
          </div>
          <h1 className="text-[26px] leading-tight font-semibold tracking-tight">{e.name}</h1>
          <p className="mt-1 flex items-center gap-1.5 text-sm text-muted">
            <MapPin className="size-3.5" /> {e.location} Â· {titleCase(e.category)}
          </p>
        </div>
        <Button variant="outline" onClick={() => setReporting(true)}>
          <Plus className="size-4" /> Report issue
        </Button>
      </div>

      <div className="grid gap-5 lg:grid-cols-[1fr_300px]">
        <section className="card overflow-hidden">
          <div className="px-5 py-4">
            <h2 className="font-semibold">Maintenance history</h2>
            <p className="text-xs text-muted">Every ticket raised against this asset, newest first</p>
          </div>
          {history.data?.items.length === 0 && (
            <EmptyState icon={<ClipboardList className="size-5" />} title="Clean record">
              No tickets have been raised for this equipment.
            </EmptyState>
          )}
          <ol className="border-t border-line">
            {history.data?.items.map((t) => (
              <li key={t.id} className="relative border-b border-line last:border-b-0">
                <Link to={`/tickets/${t.id}`} className="flex gap-4 px-5 py-4 transition hover:bg-paper">
                  <span className="mt-1.5 size-2 shrink-0 rounded-full bg-line-strong" />
                  <span className="min-w-0 flex-1">
                    <span className="flex flex-wrap items-center gap-2">
                      <span className="font-medium">{t.title}</span>
                      <PriorityBadge priority={t.priority} />
                    </span>
                    <span className="mt-0.5 line-clamp-2 text-sm text-muted">{t.description}</span>
                    <span className="mt-1.5 block text-xs text-muted">
                      <span className="font-mono">{t.ticket_number}</span> Â· {t.creator.full_name} Â· {timeAgo(t.created_at)}
                    </span>
                  </span>
                  <StatusBadge status={t.status} />
                </Link>
              </li>
            ))}
          </ol>
          {history.data && <Pagination page={history.data.page} pages={history.data.pages} total={history.data.total} onChange={setPage} />}
        </section>

        <aside className="space-y-5">
          {e.description && (
            <section className="card p-5">
              <p className="label-caps mb-2">Notes</p>
              <p className="text-sm leading-relaxed text-ink-soft">{e.description}</p>
            </section>
          )}
          {isManager(user) && (
            <section className="card p-5">
              <p className="label-caps mb-3">Condition</p>
              <select className="field" value={e.status} onChange={(ev) => changeStatus(ev.target.value as EquipmentStatus)}>
                {Object.entries(EQUIPMENT_STATUS_LABELS).map(([value, label]) => (
                  <option key={value} value={value}>{label}</option>
                ))}
              </select>
              <div className="mt-3"><ErrorNote message={error} /></div>
            </section>
          )}
          <section className="card p-5 text-sm">
            <p className="label-caps mb-2">Registered</p>
            <p>{formatDate(e.created_at)}</p>
          </section>
        </aside>
      </div>

      {reporting && (
        <NewTicketModal open equipmentId={e.id} onClose={() => setReporting(false)} onCreated={(t) => navigate(`/tickets/${t.id}`)} />
      )}
    </div>
  )
}
