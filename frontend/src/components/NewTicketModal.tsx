import { useState, type FormEvent } from 'react'

import { useApi } from '../hooks/useApi'
import { equipmentService, ticketService } from '../services/resources'
import type { Ticket, TicketPriority } from '../types'
import { getErrorMessage } from '../utils/errors'
import { ISSUE_CATEGORIES, PRIORITY_LABELS, TICKET_PRIORITIES, titleCase } from '../utils/format'
import { Button } from './Button'
import { ErrorNote, Field } from './Common'
import { Modal } from './Modal'

/** Manual ticket form, for when talking isn't practical. */
export function NewTicketModal({ open, onClose, onCreated, equipmentId }: { open: boolean; onClose: () => void; onCreated: (t: Ticket) => void; equipmentId?: number }) {
  const equipment = useApi(() => equipmentService.list({ size: 100 }), [])
  const [form, setForm] = useState({
    equipment_id: equipmentId ? String(equipmentId) : '',
    title: '',
    description: '',
    priority: 'medium' as TicketPriority,
    issue_category: 'other',
  })
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  const set = (key: keyof typeof form) => (e: { target: { value: string } }) => setForm({ ...form, [key]: e.target.value })

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    if (!form.equipment_id) return setError('Pick the equipment this is about.')
    if (form.title.trim().length < 3) return setError('Give the ticket a short title.')
    if (form.description.trim().length < 3) return setError('Describe what you found.')
    setSaving(true)
    setError('')
    try {
      const ticket = await ticketService.create({ ...form, equipment_id: Number(form.equipment_id) })
      onCreated(ticket)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal open={open} onClose={onClose} title="New ticket" description="Log an issue by hand. Location is taken from the equipment record.">
      <form onSubmit={submit} className="space-y-4">
        <Field label="Equipment">
          <select className="field" value={form.equipment_id} onChange={set('equipment_id')}>
            <option value="">Select equipment…</option>
            {equipment.data?.items.map((e) => (
              <option key={e.id} value={e.id}>
                {e.equipment_code} · {e.name}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Title">
          <input className="field" value={form.title} onChange={set('title')} placeholder="e.g. Grinding noise from pump" maxLength={200} />
        </Field>
        <Field label="What did you find?">
          <textarea className="field min-h-24" value={form.description} onChange={set('description')} maxLength={5000} />
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Priority">
            <select className="field" value={form.priority} onChange={set('priority')}>
              {TICKET_PRIORITIES.map((p) => (
                <option key={p} value={p}>{PRIORITY_LABELS[p]}</option>
              ))}
            </select>
          </Field>
          <Field label="Type">
            <select className="field" value={form.issue_category} onChange={set('issue_category')}>
              {ISSUE_CATEGORIES.map((c) => (
                <option key={c} value={c}>{titleCase(c)}</option>
              ))}
            </select>
          </Field>
        </div>
        <ErrorNote message={error} />
        <div className="flex justify-end gap-2 pt-1">
          <Button type="button" variant="ghost" onClick={onClose}>Cancel</Button>
          <Button type="submit" loading={saving}>Create ticket</Button>
        </div>
      </form>
    </Modal>
  )
}
