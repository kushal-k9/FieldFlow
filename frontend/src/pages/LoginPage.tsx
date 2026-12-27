import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router'

import { Button } from '../components/Button'
import { ErrorNote, Field } from '../components/Common'
import { useAuth } from '../hooks/useAuth'
import { AuthLayout } from '../layouts/AuthLayout'
import { getErrorMessage } from '../utils/errors'

export default function LoginPage() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (user) return <Navigate to="/" replace />

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      await login(email.trim(), password)
      navigate('/')
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout title="Sign in" subtitle="Pick up where your shift left off.">
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <Field label="Work email">
          <input className="field" type="email" autoComplete="email" required autoFocus
            value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@company.com" />
        </Field>
        <Field label="Password">
          <input className="field" type="password" autoComplete="current-password" required
            value={password} onChange={(e) => setPassword(e.target.value)} />
        </Field>
        <ErrorNote message={error} />
        <Button type="submit" className="w-full" loading={submitting} disabled={!email || !password}>
          Sign in
        </Button>
      </form>

      <p className="mt-6 text-sm text-muted">
        New to the team?{' '}
        <Link to="/register" className="font-medium text-ink underline decoration-line-strong underline-offset-4 hover:decoration-ink">
          Create an account
        </Link>
      </p>
      <p className="mt-10 rounded-lg border border-dashed border-line-strong px-3 py-2.5 text-xs leading-relaxed text-muted">
        Demo data loaded? Sign in as <span className="font-mono text-ink-soft">priya@fieldflow.dev</span> with{' '}
        <span className="font-mono text-ink-soft">FieldFlow123</span>.
      </p>
    </AuthLayout>
  )
}
