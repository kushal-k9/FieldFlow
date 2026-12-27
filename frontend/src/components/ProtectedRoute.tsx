import { Loader2 } from 'lucide-react'
import { Navigate, Outlet } from 'react-router'

import { useAuth } from '../hooks/useAuth'

/** Renders child routes only for logged-in users; otherwise redirects to /login. */
export function ProtectedRoute() {
  const { user, loading } = useAuth()

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <Loader2 className="size-6 animate-spin text-slate-400" />
      </div>
    )
  }
  return user ? <Outlet /> : <Navigate to="/login" replace />
}
