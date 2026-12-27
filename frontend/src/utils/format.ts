import type { EquipmentStatus, TicketPriority, TicketStatus } from '../types'

export const STATUS_LABELS: Record<TicketStatus, string> = {
  open: 'Open',
  in_progress: 'In progress',
  on_hold: 'On hold',
  resolved: 'Resolved',
  closed: 'Closed',
}

export const PRIORITY_LABELS: Record<TicketPriority, string> = {
  low: 'Low',
  medium: 'Medium',
  high: 'High',
  critical: 'Critical',
}

export const EQUIPMENT_STATUS_LABELS: Record<EquipmentStatus, string> = {
  operational: 'Operational',
  needs_attention: 'Needs attention',
  under_maintenance: 'Under maintenance',
  out_of_service: 'Out of service',
}

export const TICKET_STATUSES = Object.keys(STATUS_LABELS) as TicketStatus[]
export const TICKET_PRIORITIES = Object.keys(PRIORITY_LABELS) as TicketPriority[]
export const ISSUE_CATEGORIES = ['mechanical', 'electrical', 'plumbing', 'hvac', 'safety', 'other']

const ACRONYMS: Record<string, string> = { hvac: 'HVAC' }

export function titleCase(value: string): string {
  if (ACRONYMS[value]) return ACRONYMS[value]
  return value.replace(/_/g, ' ').replace(/^\w/, (c) => c.toUpperCase())
}

const relative = new Intl.RelativeTimeFormat('en', { numeric: 'auto' })

/** "3 minutes ago", "yesterday", or a date for anything older than a week. */
export function timeAgo(iso: string): string {
  const seconds = (new Date(iso).getTime() - Date.now()) / 1000
  const abs = Math.abs(seconds)
  if (abs < 60) return 'just now'
  if (abs < 3600) return relative.format(Math.round(seconds / 60), 'minute')
  if (abs < 86400) return relative.format(Math.round(seconds / 3600), 'hour')
  if (abs < 604800) return relative.format(Math.round(seconds / 86400), 'day')
  return formatDate(iso)
}

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
}

export function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString('en-GB', {
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function greeting(): string {
  const hour = new Date().getHours()
  if (hour < 12) return 'Good morning'
  if (hour < 18) return 'Good afternoon'
  return 'Good evening'
}
