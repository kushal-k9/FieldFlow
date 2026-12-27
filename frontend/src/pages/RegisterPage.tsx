import { useState, type ChangeEvent, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router'

import { Button } from '../components/Button'
import { ErrorNote, Field } from '../components/Common'
import { useAuth } from '../hooks/useAuth'
import { AuthLayout } from '../layouts/AuthLayout'
import { getErrorMessage } from '../utils/errors'

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

function validate(form: { full_name: string; email: string; password: string }) {
  if (form.full_name.trim().length < 2) return 'Please enter your full name.'
  if (!EMAIL_PATTERN.test(form.email)) return "That email address doesn't look right."
  if (form.password.length < 8) return 'Use at least 8 characters for your password.'
  return ''
}

export default function RegisterPage() {
  const { user, register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ full_name: '', email: '', password: '' })
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (user) return <Navigate to="/" replace />

  const update = (field: keyof typeof form) => (e: ChangeEvent<HTMLInputElement>) =>
    setForm({ ...form, [field]: e.target.value })

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    const problem = validate(form)
    if (problem) return setError(problem)

    setError('')
    setSubmitting(true)
    try {
      await register({ ...form, email: form.email.trim() })
      navigate('/assistant')
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  const strength = Math.min(4, Math.floor(form.password.length / 3))

  return (
    <AuthLayout title="Create your account" subtitle="Technician accounts can report and update work. A supervisor can upgrade you later.">
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <Field label="Full name">
          <input className="field" autoComplete="name" value={form.full_name} onChange={update('full_name')} autoFocus />
        </Field>
        <Field label="Work email">
          <input className="field" type="email" autoComplete="email" value={form.email} onChange={update('email')} />
        </Field>
        <Field label="Password" hint="At least 8 characters.">
          <input className="field" type="password" autoComplete="new-password" value={form.password} onChange={update('password')} />
          <span className="mt-2 flex gap-1" aria-hidden="true">
            {[0, 1, 2, 3].map((i) => (
              <span key={i} className={`h-1 flex-1 rounded-full transition ${i < strength ? 'bg-ink' : 'bg-line'}`} />
            ))}
          </span>
        </Field>
        <ErrorNote message={error} />
        <Button type="submit" className="w-full" loading={submitting}>
          Create account
        </Button>
      </form>
      <p className="mt-6 text-sm text-muted">
        Already have an account?{' '}
        <Link to="/login" className="font-medium text-ink underline decoration-line-strong underline-offset-4 hover:decoration-ink">
          Sign in
        </Link>
      </p>
    </AuthLayout>
  )
}
