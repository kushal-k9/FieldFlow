import { MapPin, Plus, Search, Wrench } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router'

import { EquipmentStatusBadge } from '../components/Badges'
import { Button } from '../components/Button'
import { EmptyState, ErrorNote, Field, PageHeader, Pagination, Spinner } from '../components/Common'
import { Modal } from '../components/Modal'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { useDebounced } from '../hooks/useDebounced'
import { equipmentService, type NewEquipment } from '../services/resources'
import type { EquipmentStatus } from '../types'
import { getErrorMessage } from '../utils/errors'
import { EQUIPMENT_STATUS_LABELS, titleCase } from '../utils/format'
import { isManager } from '../utils/permissions'

const STATUSES = Object.keys(EQUIPMENT_STATUS_LABELS) as EquipmentStatus[]
const EMPTY: NewEquipment = { equipment_code: '', name: '', location: '', category: '', description: '' }

function AddEquipmentModal({ open, onClose, onCreated }: { open: boolean; onClose: () => void; onCreated: (id: number) => void }) {
  const [form, setForm] = useState<NewEquipment>(EMPTY)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const set = (key: keyof NewEquipment) => (e: { target: { value: string } }) => setForm({ ...form, [key]: e.target.value })

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    if (!form.equipment_code.trim() || !form.name.trim() || !form.location.trim() || !form.category.trim()) {
      return setError('Code, name, location and category are all required.')
    }
    setSaving(true)
    setError('')
    try {
      const created = await equipmentService.create({ ...form, description: form.description || undefined })
      setForm(EMPTY)
      onCreated(created.id)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal open={open} onClose={onClose} title="Add equipment" description="Technicians will refer to it by its code.">
      <form onSubmit={submit} className="space-y-4">
        <div className="grid grid-cols-[140px_1fr] gap-3">
          <Field label="Code" hint="e.g. PUMP-303">
            <input className="field font-mono uppercase" value={form.equipment_code} onChange={set('equipment_code')} maxLength={50} />
          </Field>
          <Field label="Name">
            <input className="field" value={form.name} onChange={set('name')} maxLength={150} />
          </Field>
        </div>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Location">
            <input className="field" value={form.location} onChange={set('location')} placeholder="Floor 3, plant room B" maxLength={150} />
          </Field>
          <Field label="Category">
            <input className="field" value={form.category} onChange={set('category')} placeholder="pump, hvac…" maxLength={50} />
          </Field>
        </div>
        <Field label="Notes (optional)">
          <textarea className="field min-h-20" value={form.description} onChange={set('description')} maxLength={2000} />
        </Field>
        <ErrorNote message={error} />
        <div className="flex justify-end gap-2">
          <Button type="button" variant="ghost" onClick={onClose}>Cancel</Button>
          <Button type="submit" loading={saving}>Add equipment</Button>
        </div>
      </form>
    </Modal>
  )
}

export default function EquipmentPage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState<EquipmentStatus | ''>('')
  const [page, setPage] = useState(1)
  const [adding, setAdding] = useState(false)
  const debouncedSearch = useDebounced(search)

  const equipment = useApi(() => equipmentService.list({ page, size: 12, search: debouncedSearch, status }), [page, debouncedSearch, status])

  return (
    <div className="animate-rise">
      <PageHeader eyebrow="Assets" title="Equipment">
        {isManager(user) && (
          <Button onClick={() => setAdding(true)} variant="outline">
            <Plus className="size-4" /> Add equipment
          </Button>
        )}
      </PageHeader>

      <div className="mb-4 flex flex-wrap gap-2">
        <label className="relative min-w-[220px] flex-1">
          <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted" />
          <input className="field pl-9" placeholder="Search code, name or location…" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1) }} />
        </label>
        <select className="field w-auto" value={status} onChange={(e) => { setStatus(e.target.value as EquipmentStatus | ''); setPage(1) }} aria-label="Status">
          <option value="">Any condition</option>
          {STATUSES.map((s) => <option key={s} value={s}>{EQUIPMENT_STATUS_LABELS[s]}</option>)}
        </select>
      </div>

      <ErrorNote message={equipment.error} />
      {equipment.loading && !equipment.data && <Spinner label="Loading equipment" />}
      {equipment.data?.items.length === 0 && (
        <div className="card">
          <EmptyState icon={<Wrench className="size-5" />} title="No equipment found">
            {isManager(user) ? 'Add your first asset so technicians can report against it.' : 'Ask a supervisor to register equipment.'}
          </EmptyState>
        </div>
      )}

      <div className={`grid gap-3 sm:grid-cols-2 xl:grid-cols-3 ${equipment.loading ? 'opacity-60' : ''}`}>
        {equipment.data?.items.map((e) => (
          <Link key={e.id} to={`/equipment/${e.id}`} className="card group flex flex-col p-5 transition hover:border-ink">
            <div className="flex items-start justify-between gap-3">
              <span className="code-tag">{e.equipment_code}</span>
              <EquipmentStatusBadge status={e.status} />
            </div>
            <h2 className="mt-3 font-semibold group-hover:underline group-hover:underline-offset-4">{e.name}</h2>
            <p className="mt-1 line-clamp-2 text-sm text-muted">{e.description ?? titleCase(e.category)}</p>
            <p className="mt-auto flex items-center gap-1.5 pt-4 text-xs text-ink-soft">
              <MapPin className="size-3.5 text-muted" /> {e.location}
            </p>
          </Link>
        ))}
      </div>

      {equipment.data && equipment.data.pages > 1 && (
        <div className="card mt-4">
          <Pagination page={equipment.data.page} pages={equipment.data.pages} total={equipment.data.total} onChange={setPage} />
        </div>
      )}

      <AddEquipmentModal open={adding} onClose={() => setAdding(false)} onCreated={(id) => navigate(`/equipment/${id}`)} />
    </div>
  )
}
