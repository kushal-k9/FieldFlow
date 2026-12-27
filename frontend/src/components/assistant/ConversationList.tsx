import { MessageSquarePlus, Trash2 } from 'lucide-react'

import type { Conversation } from '../../types'
import { timeAgo } from '../../utils/format'

interface Props {
  conversations: Conversation[]
  activeId: number | null
  onSelect: (id: number) => void
  onNew: () => void
  onDelete: (id: number) => void
}

export function ConversationList({ conversations, activeId, onSelect, onNew, onDelete }: Props) {
  return (
    <div className="flex h-full flex-col">
      <div className="flex items-center justify-between px-4 pt-4 pb-3">
        <p className="label-caps">Sessions</p>
        <button onClick={onNew} className="flex items-center gap-1.5 rounded-md px-2 py-1 text-xs font-medium text-ink-soft hover:bg-paper-dark hover:text-ink">
          <MessageSquarePlus className="size-3.5" /> New
        </button>
      </div>
      <ul className="flex-1 space-y-0.5 overflow-y-auto px-2 pb-3">
        {conversations.length === 0 && <li className="px-3 py-6 text-center text-xs text-muted">No sessions yet</li>}
        {conversations.map((c) => (
          <li key={c.id} className="group relative">
            <button
              onClick={() => onSelect(c.id)}
              className={`w-full rounded-lg px-3 py-2.5 pr-8 text-left transition ${
                c.id === activeId ? 'bg-card shadow-sm ring-1 ring-line' : 'hover:bg-paper-dark'
              }`}
            >
              <span className="block truncate text-[13px] font-medium">{c.title}</span>
              <span className="text-[11px] text-muted">{timeAgo(c.updated_at)}</span>
            </button>
            <button
              onClick={() => onDelete(c.id)}
              className="absolute top-1/2 right-1.5 -translate-y-1/2 rounded p-1 text-muted opacity-0 transition group-hover:opacity-100 hover:bg-red-50 hover:text-red-700 focus:opacity-100"
              aria-label={`Delete ${c.title}`}
            >
              <Trash2 className="size-3.5" />
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}
