import { BookOpen, FileText, Plus, Search, X } from 'lucide-react'
import { useState, type FormEvent } from 'react'

import { Button } from '../components/Button'
import { EmptyState, ErrorNote, Field, PageHeader, Pagination, Spinner } from '../components/Common'
import { Modal } from '../components/Modal'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { useDebounced } from '../hooks/useDebounced'
import { equipmentService, knowledgeService } from '../services/resources'
import type { KnowledgeDocument } from '../types'
import { getErrorMessage } from '../utils/errors'
import { formatDate, titleCase } from '../utils/format'
import { isManager } from '../utils/permissions'

function AddDocumentModal({ open, onClose, onCreated }: { open: boolean; onClose: () => void; onCreated: () => void }) {
  const equipment = useApi(() => equipmentService.list({ size: 100 }), [])
  const [form, setForm] = useState({ title: '', category: 'troubleshooting', equipment_id: '', content: '' })
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const set = (key: keyof typeof form) => (e: { target: { value: string } }) => setForm({ ...form, [key]: e.target.value })

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    if (form.title.trim().length < 3) return setError('Add a title.')
    if (form.content.trim().length < 10) return setError('The guide needs some content (at least 10 characters).')
    setSaving(true)
    setError('')
    try {
      await knowledgeService.create({ ...form, equipment_id: form.equipment_id ? Number(form.equipment_id) : null })
      setForm({ title: '', category: 'troubleshooting', equipment_id: '', content: '' })
      onCreated()
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal open={open} onClose={onClose} title="Add a guide" description="The assistant quotes these when technicians ask for help." wide>
      <form onSubmit={submit} className="space-y-4">
        <Field label="Title">
          <input className="field" value={form.title} onChange={set('title')} maxLength={200} placeholder="e.g. Boiler lockout reset procedure" />
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Category">
            <input className="field" value={form.category} onChange={set('category')} maxLength={50} />
          </Field>
          <Field label="Applies to">
            <select className="field" value={form.equipment_id} onChange={set('equipment_id')}>
              <option value="">All equipment (general)</option>
              {equipment.data?.items.map((e) => <option key={e.id} value={e.id}>{e.equipment_code} Â· {e.name}</option>)}
            </select>
          </Field>
        </div>
        <Field label="Content" hint="Write steps the way you'd explain them on site. Safety notes first.">
          <textarea className="field min-h-48 font-mono text-[13px] leading-relaxed" value={form.content} onChange={set('content')} maxLength={20000} />
        </Field>
        <ErrorNote message={error} />
        <div className="flex justify-end gap-2">
          <Button type="button" variant="ghost" onClick={onClose}>Cancel</Button>
          <Button type="submit" loading={saving}>Save guide</Button>
        </div>
      </form>
    </Modal>
  )
}

function DocumentCard({ doc, onOpen }: { doc: KnowledgeDocument; onOpen: () => void }) {
  return (
    <button onClick={onOpen} className="card flex w-full gap-4 p-5 text-left transition hover:border-ink">
      <FileText className="mt-0.5 size-5 shrink-0 text-muted" strokeWidth={1.5} />
      <span className="min-w-0 flex-1">
        <span className="block font-medium">{doc.title}</span>
        <span className="mt-1 line-clamp-2 text-sm text-muted">{doc.content}</span>
        <span className="mt-2.5 flex flex-wrap items-center gap-2 text-xs text-muted">
          <span className="rounded-full border border-line px-2 py-0.5">{titleCase(doc.category)}</span>
          {doc.equipment ? <span className="code-tag !text-[11px]">{doc.equipment.equipment_code}</span> : <span>General</span>}
        </span>
      </span>
    </button>
  )
}

export default function KnowledgePage() {
  const { user } = useAuth()
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(1)
  const [adding, setAdding] = useState(false)
  const [open, setOpen] = useState<KnowledgeDocument | null>(null)
  const debounced = useDebounced(query.trim(), 350)
  const searching = debounced.length >= 2

  const listing = useApi(() => knowledgeService.list({ page, size: 10 }), [page])
  const results = useApi(() => (searching ? knowledgeService.search(debounced) : Promise.resolve(null)), [debounced])

  const docs = searching ? results.data ?? [] : listing.data?.items ?? []
  const loading = searching ? results.loading : listing.loading

  return (
    <div className="animate-rise">
      <PageHeader eyebrow="Reference" title="Knowledge base">
        {isManager(user) && (
          <Button variant="outline" onClick={() => setAdding(true)}>
            <Plus className="size-4" /> Add guide
          </Button>
        )}
      </PageHeader>

      <label className="relative mb-5 block">
        <Search className="pointer-events-none absolute top-1/2 left-4 size-5 -translate-y-1/2 text-muted" />
        <input
          className="field h-12 pl-11 text-base"
          placeholder="Describe the symptomâ€¦ e.g. pump vibration, boiler lockout"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        {query && (
          <button onClick={() => setQuery('')} className="absolute top-1/2 right-3 -translate-y-1/2 rounded p-1 text-muted hover:text-ink" aria-label="Clear search">
            <X className="size-4" />
          </button>
        )}
      </label>

      {searching && !loading && <p className="mb-3 text-sm text-muted">{docs.length} guide{docs.length === 1 ? '' : 's'} match â€œ{debounced}â€</p>}
      <ErrorNote message={searching ? results.error : listing.error} />
      {loading && docs.length === 0 && <Spinner />}

      {!loading && docs.length === 0 && (
        <div className="card">
          <EmptyState icon={<BookOpen className="size-5" />} title={searching ? 'Nothing matches that' : 'No guides yet'}>
            {searching ? 'Try fewer or different words.' : 'Supervisors can add troubleshooting guides here.'}
          </EmptyState>
        </div>
      )}

      <div className="grid gap-3 lg:grid-cols-2">
        {docs.map((doc) => <DocumentCard key={doc.id} doc={doc} onOpen={() => setOpen(doc)} />)}
      </div>

      {!searching && listing.data && listing.data.pages > 1 && (
        <div className="card mt-4">
          <Pagination page={listing.data.page} pages={listing.data.pages} total={listing.data.total} onChange={setPage} />
        </div>
      )}

      <AddDocumentModal open={adding} onClose={() => setAdding(false)} onCreated={() => { setAdding(false); listing.reload() }} />

      <Modal open={!!open} onClose={() => setOpen(null)} title={open?.title ?? ''} wide
        description={open ? `${titleCase(open.category)} Â· ${open.equipment ? open.equipment.equipment_code : 'General'} Â· added ${formatDate(open.created_at)}` : ''}>
        <div className="max-h-[60vh] overflow-y-auto rounded-lg bg-paper p-4 text-[14px] leading-relaxed whitespace-pre-wrap">{open?.content}</div>
      </Modal>
    </div>
  )
}
