import type { RegisterPayload, TokenResponse, User } from '../types'
import { api } from './api'

export const authService = {
  async login(email: string, password: string): Promise<string> {
    // The backend uses the OAuth2 form standard: email goes in the "username" field.
    const form = new URLSearchParams({ username: email, password })
    const { data } = await api.post<TokenResponse>('/auth/login', form)
    return data.access_token
  },

  async register(payload: RegisterPayload): Promise<User> {
    const { data } = await api.post<User>('/auth/register', payload)
    return data
  },

  async me(): Promise<User> {
    const { data } = await api.get<User>('/auth/me')
    return data
  },
}
