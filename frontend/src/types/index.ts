export type UserRole = 'technician' | 'supervisor' | 'admin'
export type EquipmentStatus = 'operational' | 'needs_attention' | 'under_maintenance' | 'out_of_service'
export type TicketPriority = 'low' | 'medium' | 'high' | 'critical'
export type TicketStatus = 'open' | 'in_progress' | 'on_hold' | 'resolved' | 'closed'
export type IssueCategory = 'mechanical' | 'electrical' | 'plumbing' | 'hvac' | 'safety' | 'other'
export type MessageRole = 'user' | 'assistant' | 'tool'
export type MessageType = 'text' | 'voice' | 'tool_call' | 'tool_result'

export interface Page<T> {
  items: T[]
  total: number
  page: number
  size: number
  pages: number
}

export interface User {
  id: number
  full_name: string
  email: string
  role: UserRole
  created_at: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
}

export interface RegisterPayload {
  full_name: string
  email: string
  password: string
}

export interface Equipment {
  id: number
  equipment_code: string
  name: string
  description: string | null
  location: string
  category: string
  status: EquipmentStatus
  created_at: string
}

export interface EquipmentBrief {
  id: number
  equipment_code: string
  name: string
}

export interface Ticket {
  id: number
  ticket_number: string
  title: string
  description: string
  issue_category: IssueCategory
  priority: TicketPriority
  status: TicketStatus
  location: string | null
  ai_generated_summary: string | null
  conversation_id: number | null
  equipment: EquipmentBrief
  creator: { id: number; full_name: string }
  created_at: string
  updated_at: string
}

export interface Conversation {
  id: number
  title: string
  status: 'active' | 'archived'
  created_at: string
  updated_at: string
}

export interface Message {
  id: number
  conversation_id: number
  role: MessageRole
  content: string
  message_type: MessageType
  created_at: string
}

export interface KnowledgeDocument {
  id: number
  title: string
  content: string
  category: string
  equipment_id: number | null
  equipment: EquipmentBrief | null
  created_at: string
}

export interface AgentAction {
  tool: string
  ok: boolean
  status: 'done' | 'confirmation_required' | 'error'
  detail: string | null
  ticket_number: string | null
}

export interface VoiceTurn {
  conversation_id: number
  transcript: string
  reply: string
  actions: AgentAction[]
  audio_base64: string | null
  audio_mime: string | null
  tts_provider: string
}

export interface AgentReply {
  conversation_id: number
  reply: string
  actions: AgentAction[]
}

export interface DashboardStats {
  total_equipment: number
  equipment_needing_attention: number
  total_tickets: number
  open_tickets: number
  high_priority_open: number
  resolved_last_7_days: number
  tickets_by_status: Record<TicketStatus, number>
  tickets_by_priority: Record<TicketPriority, number>
}

export interface MaintenanceSummary {
  days: number
  daily: { day: string; created: number; resolved: number }[]
  by_category: { label: string; count: number }[]
  top_equipment: { label: string; count: number }[]
}
