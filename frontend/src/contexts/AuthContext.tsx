import { createContext, useCallback, useEffect, useState, type ReactNode } from 'react'

import { TOKEN_KEY } from '../services/api'
import { authService } from '../services/authService'
import type { RegisterPayload, User } from '../types'

export interface AuthContextValue {
  user: User | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (payload: RegisterPayload) => Promise<void>
  logout: () => void
}

export const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY)
    setUser(null)
  }, [])

  // On page load, restore the session if a valid token is stored.
  useEffect(() => {
    if (!localStorage.getItem(TOKEN_KEY)) {
      setLoading(false)
      return
    }
    authService
      .me()
      .then(setUser)
      .catch(logout)
      .finally(() => setLoading(false))
  }, [logout])

  const login = async (email: string, password: string) => {
    const token = await authService.login(email, password)
    localStorage.setItem(TOKEN_KEY, token)
    setUser(await authService.me())
  }

  const register = async (payload: RegisterPayload) => {
    await authService.register(payload)
    await login(payload.email, payload.password)
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  )
}
