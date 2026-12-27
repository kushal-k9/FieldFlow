/** Typed API calls for every backend resource (auth lives in authService.ts). */
import type {
  AgentReply,
  Conversation,
  DashboardStats,
  Equipment,
  EquipmentStatus,
  KnowledgeDocument,
  MaintenanceSummary,
  Message,
  Page,
  Ticket,
  TicketPriority,
  TicketStatus,
  VoiceTurn,
} from '../types'
import { api, cleanParams } from './api'

export interface TicketFilters {
  page?: number
  size?: number
  search?: string
  status?: TicketStatus | ''
  priority?: TicketPriority | ''
  equipment_id?: number
}

export interface NewTicket {
  equipment_id: number
  title: string
  description: string
  priority: TicketPriority
  issue_category: string
  location?: string
}

export const ticketService = {
  list: (filters: TicketFilters = {}) =>
    api.get<Page<Ticket>>('/tickets', { params: cleanParams(filters) }).then((r) => r.data),
  get: (id: number) => api.get<Ticket>(`/tickets/${id}`).then((r) => r.data),
  create: (data: NewTicket) => api.post<Ticket>('/tickets', data).then((r) => r.data),
  update: (id: number, data: Partial<Pick<Ticket, 'status' | 'priority' | 'title' | 'description'>>) =>
    api.patch<Ticket>(`/tickets/${id}`, data).then((r) => r.data),
}

export interface EquipmentFilters {
  page?: number
  size?: number
  search?: string
  status?: EquipmentStatus | ''
  category?: string
}

export type NewEquipment = Pick<Equipment, 'equipment_code' | 'name' | 'location' | 'category'> & {
  description?: string
  status?: EquipmentStatus
}

export const equipmentService = {
  list: (filters: EquipmentFilters = {}) =>
    api.get<Page<Equipment>>('/equipment', { params: cleanParams(filters) }).then((r) => r.data),
  get: (id: number) => api.get<Equipment>(`/equipment/${id}`).then((r) => r.data),
  create: (data: NewEquipment) => api.post<Equipment>('/equipment', data).then((r) => r.data),
  update: (id: number, data: Partial<NewEquipment>) => api.patch<Equipment>(`/equipment/${id}`, data).then((r) => r.data),
}

export const knowledgeService = {
  list: (params: { page?: number; size?: number; category?: string } = {}) =>
    api.get<Page<KnowledgeDocument>>('/knowledge', { params: cleanParams(params) }).then((r) => r.data),
  search: (q: string, equipment_code?: string) =>
    api
      .get<KnowledgeDocument[]>('/knowledge/search', { params: cleanParams({ q, equipment_code, limit: 10 }) })
      .then((r) => r.data),
  get: (id: number) => api.get<KnowledgeDocument>(`/knowledge/${id}`).then((r) => r.data),
  create: (data: { title: string; content: string; category: string; equipment_id?: number | null }) =>
    api.post<KnowledgeDocument>('/knowledge', data).then((r) => r.data),
}

export const conversationService = {
  list: () => api.get<Page<Conversation>>('/conversations', { params: { size: 50 } }).then((r) => r.data),
  create: () => api.post<Conversation>('/conversations', {}).then((r) => r.data),
  messages: (id: number) => api.get<Message[]>(`/conversations/${id}/messages`).then((r) => r.data),
  remove: (id: number) => api.delete(`/conversations/${id}`),
}

export const voiceService = {
  turn: (audio: Blob, conversationId?: number) => {
    const form = new FormData()
    const extension = audio.type.includes('ogg') ? 'ogg' : audio.type.includes('mp4') ? 'm4a' : 'webm'
    form.append('audio', audio, `recording.${extension}`)
    if (conversationId) form.append('conversation_id', String(conversationId))
    return api.post<VoiceTurn>('/voice/turn', form, { timeout: 120_000 }).then((r) => r.data)
  },
  respond: (text: string, conversationId?: number) =>
    api.post<AgentReply>('/voice/respond', { text, conversation_id: conversationId }).then((r) => r.data),
}

export const dashboardService = {
  stats: () => api.get<DashboardStats>('/dashboard/stats').then((r) => r.data),
  recent: () => api.get<Ticket[]>('/dashboard/recent-tickets', { params: { limit: 6 } }).then((r) => r.data),
  summary: () => api.get<MaintenanceSummary>('/dashboard/maintenance-summary').then((r) => r.data),
}
