import { BookOpen, CheckCircle2, CircleAlert, Clock3, History, Search, Ticket, Wrench } from 'lucide-react'
import { Link } from 'react-router'

import type { Message } from '../../types'
import { formatDateTime } from '../../utils/format'

interface ToolRecord {
  tool: string
  state?: string
  key?: string
  args?: Record<string, unknown>
  result?: { ok?: boolean; ticket?: { id: number; ticket_number: string }; count?: number; equipment?: { equipment_code: string } }
}

const TOOL_ICONS: Record<string, typeof Ticket> = {
  create_maintenance_ticket: Ticket,
  update_ticket_status: CheckCircle2,
  get_equipment_details: Wrench,
  search_maintenance_history: History,
  search_knowledge_base: BookOpen,
  get_ticket_details: Search,
}

/** One-line, human description of what the agent did with a tool. */
function describe(record: ToolRecord, type: Message['message_type']) {
  const args = record.args ?? {}
  if (type === 'tool_call') {
    const what = record.tool === 'create_maintenance_ticket' ? `create a ticket for ${args.equipment_code}` : `set ${args.ticket_number} to ${String(args.new_status).replace('_', ' ')}`
    return record.state === 'awaiting_confirmation'
      ? { text: `Waiting for your go-ahead to ${what}`, pending: true }
      : { text: `You confirmed: ${what}`, pending: false }
  }
  const result = record.result ?? {}
  switch (record.tool) {
    case 'create_maintenance_ticket':
      return { text: 'Created ticket', ticket: result.ticket }
    case 'update_ticket_status':
      return { text: 'Updated ticket', ticket: result.ticket }
    case 'get_equipment_details':
      return { text: `Checked equipment record ${result.equipment?.equipment_code ?? ''}` }
    case 'search_maintenance_history':
      return { text: `Looked through maintenance history (${result.count ?? 0} found)` }
    case 'search_knowledge_base':
      return { text: `Searched the knowledge base (${result.count ?? 0} guides)` }
    case 'get_ticket_details':
      return { text: 'Looked up ticket', ticket: result.ticket }
    default:
      return { text: record.tool }
  }
}

function ToolLine({ message }: { message: Message }) {
  let record: ToolRecord
  try {
    record = JSON.parse(message.content)
  } catch {
    return null
  }
  const info = describe(record, message.message_type)
  const Icon = 'pending' in info && info.pending ? Clock3 : (TOOL_ICONS[record.tool] ?? CircleAlert)

  return (
    <li className="flex items-center gap-2 pl-1 text-xs text-muted">
      <span className="h-px w-5 bg-line-strong" />
      <Icon className={`size-3.5 ${'pending' in info && info.pending ? 'text-accent' : ''}`} />
      <span>{info.text}</span>
      {'ticket' in info && info.ticket && (
        <Link to={`/tickets/${info.ticket.id}`} className="code-tag !text-[11px] hover:bg-line">
          {info.ticket.ticket_number}
        </Link>
      )}
    </li>
  )
}

export function MessageLog({ messages, pendingText, thinkingLabel }: { messages: Message[]; pendingText: string | null; thinkingLabel: string | null }) {
  return (
    <ol className="space-y-4">
      {messages.map((message) => {
        if (message.role === 'tool') return <ToolLine key={message.id} message={message} />
        const mine = message.role === 'user'
        return (
          <li key={message.id} className={`flex animate-rise flex-col ${mine ? 'items-end' : 'items-start'}`}>
            <span className="mb-1 px-1 text-[11px] text-muted">
              {mine ? 'You' : 'FieldFlow'} · {formatDateTime(message.created_at)}
              {message.message_type === 'voice' && ' · voice'}
            </span>
            <p
              className={`max-w-[min(560px,88%)] rounded-2xl px-4 py-2.5 text-[15px] leading-relaxed whitespace-pre-wrap ${
                mine ? 'rounded-br-md bg-ink text-paper' : 'rounded-bl-md border border-line bg-card text-ink'
              }`}
            >
              {message.content}
            </p>
          </li>
        )
      })}

      {pendingText !== null && (
        <li className="flex flex-col items-end">
          <span className="mb-1 px-1 text-[11px] text-muted">You · now</span>
          <p className="max-w-[88%] rounded-2xl rounded-br-md bg-ink/80 px-4 py-2.5 text-[15px] text-paper">
            {pendingText || <span className="italic opacity-70">Transcribing…</span>}
          </p>
        </li>
      )}
      {thinkingLabel && (
        <li className="flex items-center gap-2 pl-1 text-sm text-muted">
          <span className="flex gap-1">
            {[0, 1, 2].map((i) => (
              <span key={i} className="size-1.5 animate-bounce rounded-full bg-muted" style={{ animationDelay: `${i * 120}ms` }} />
            ))}
          </span>
          {thinkingLabel}
        </li>
      )}
    </ol>
  )
}
