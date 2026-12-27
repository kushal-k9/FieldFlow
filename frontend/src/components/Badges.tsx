import { AlertTriangle, ArrowDown, ArrowUp, Minus } from 'lucide-react'

import type { EquipmentStatus, TicketPriority, TicketStatus } from '../types'
import { EQUIPMENT_STATUS_LABELS, PRIORITY_LABELS, STATUS_LABELS } from '../utils/format'

// Every badge pairs color with an icon or dot + a word, so meaning never relies on color alone.

const STATUS_STYLES: Record<TicketStatus, string> = {
  open: 'bg-sky-50 text-sky-800 ring-sky-200',
  in_progress: 'bg-amber-50 text-amber-800 ring-amber-200',
  on_hold: 'bg-stone-100 text-stone-700 ring-stone-300',
  resolved: 'bg-emerald-50 text-emerald-800 ring-emerald-200',
  closed: 'bg-stone-100 text-stone-500 ring-stone-200',
}

const DOT: Record<TicketStatus, string> = {
  open: 'bg-sky-500',
  in_progress: 'bg-amber-500',
  on_hold: 'bg-stone-400',
  resolved: 'bg-emerald-500',
  closed: 'bg-stone-300',
}

export function StatusBadge({ status }: { status: TicketStatus }) {
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${STATUS_STYLES[status]}`}>
      <span className={`size-1.5 rounded-full ${DOT[status]}`} />
      {STATUS_LABELS[status]}
    </span>
  )
}

const PRIORITY_STYLES: Record<TicketPriority, { className: string; Icon: typeof ArrowUp }> = {
  low: { className: 'text-stone-500', Icon: ArrowDown },
  medium: { className: 'text-ink-soft', Icon: Minus },
  high: { className: 'text-orange-700', Icon: ArrowUp },
  critical: { className: 'text-red-700 bg-red-50 ring-1 ring-inset ring-red-200 px-1.5', Icon: AlertTriangle },
}

export function PriorityBadge({ priority }: { priority: TicketPriority }) {
  const { className, Icon } = PRIORITY_STYLES[priority]
  return (
    <span className={`inline-flex items-center gap-1 rounded-md py-0.5 text-xs font-semibold ${className}`}>
      <Icon className="size-3.5" strokeWidth={2.5} />
      {PRIORITY_LABELS[priority]}
    </span>
  )
}

const EQUIPMENT_STYLES: Record<EquipmentStatus, string> = {
  operational: 'bg-emerald-500',
  needs_attention: 'bg-amber-500',
  under_maintenance: 'bg-sky-500',
  out_of_service: 'bg-red-600',
}

export function EquipmentStatusBadge({ status }: { status: EquipmentStatus }) {
  return (
    <span className="inline-flex items-center gap-1.5 text-xs font-medium text-ink-soft">
      <span className={`size-2 rounded-full ${EQUIPMENT_STYLES[status]}`} />
      {EQUIPMENT_STATUS_LABELS[status]}
    </span>
  )
}
