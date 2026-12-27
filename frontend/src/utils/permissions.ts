import type { User } from '../types'

/** Mirrors the backend rules so the UI hides buttons that would only return 403. */
export const isManager = (user: User | null) => user?.role === 'supervisor' || user?.role === 'admin'
