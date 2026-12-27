import axios from 'axios'

export const TOKEN_KEY = 'fieldflow_token'

// One shared HTTP client. The base URL is relative so the Vite proxy (dev) or nginx (prod) handles routing.
export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? '/api',
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// An expired or revoked token: drop it and go back to the login screen.
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const isLoginCall = error.config?.url?.includes('/auth/login')
    if (error.response?.status === 401 && !isLoginCall && localStorage.getItem(TOKEN_KEY)) {
      localStorage.removeItem(TOKEN_KEY)
      window.location.assign('/login')
    }
    return Promise.reject(error)
  },
)

/** Drop empty filter values so they don't end up in the query string as "?status=". */
export function cleanParams<T extends object>(params: T): Partial<T> {
  return Object.fromEntries(Object.entries(params).filter(([, v]) => v !== '' && v !== undefined && v !== null)) as Partial<T>
}

export function wsUrl(path: string): string {
  // On Netlify the socket goes straight to the backend (VITE_BACKEND_URL), because Netlify's
  // /api proxy does not carry WebSockets. Elsewhere it uses the same base as the HTTP client.
  const backendUrl: string | undefined = import.meta.env.VITE_BACKEND_URL
  const base = backendUrl ? `${backendUrl.replace(/\/+$/, '')}/api` : (import.meta.env.VITE_API_URL ?? '/api')
  const url = new URL(base + path, window.location.href)
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
  url.searchParams.set('token', localStorage.getItem(TOKEN_KEY) ?? '')
  return url.toString()
}
