import { useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { register } from '../api.js'

const FIELDS = [
  { name: 'name', label: 'Full name', type: 'text', autoComplete: 'name', placeholder: 'Asha Verma' },
  {
    name: 'email',
    label: 'Email',
    type: 'email',
    autoComplete: 'email',
    placeholder: 'asha@example.com',
  },
  {
    name: 'password',
    label: 'Password',
    type: 'password',
    autoComplete: 'new-password',
    hint: 'At least 8 characters.',
  },
  {
    name: 'confirmPassword',
    label: 'Confirm password',
    type: 'password',
    autoComplete: 'new-password',
  },
]

/**
 * Checks made before sending, so every message appears together, including the
 * confirmation, which the API never sees. The API still checks everything else.
 */
function findErrors({ name, email, password, confirmPassword }) {
  const errors = {}
  if (!name.trim()) errors.name = 'Enter your full name.'
  if (!/^\S+@\S+\.\S+$/.test(email.trim())) {
    errors.email = 'Enter a valid email address, like asha@example.com.'
  }
  if (password.length < 8) errors.password = 'Password must be at least 8 characters.'
  if (password !== confirmPassword) errors.confirmPassword = 'The passwords do not match.'
  return errors
}

function Field({ name, label, hint, error, ...inputProps }) {
  const message = error ?? hint
  return (
    <div className="mt-4">
      <label htmlFor={name} className="block text-slate-900">
        {label}
      </label>
      <input
        id={name}
        name={name}
        aria-invalid={Boolean(error)}
        aria-describedby={message ? `${name}-message` : undefined}
        className={`mt-1 w-full rounded border px-3 py-2 ${error ? 'border-red-700' : 'border-slate-400'}`}
        {...inputProps}
      />
      {message && (
        <p
          id={`${name}-message`}
          className={`mt-1 text-sm ${error ? 'text-red-700' : 'text-slate-600'}`}
        >
          {message}
        </p>
      )}
    </div>
  )
}

export default function Register() {
  const navigate = useNavigate()
  const [fieldErrors, setFieldErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [sending, setSending] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    const details = Object.fromEntries(new FormData(event.currentTarget))
    const errors = findErrors(details)
    setFieldErrors(errors)
    setFormError('')
    if (Object.keys(errors).length > 0) return

    setSending(true)
    const { error } = await register(details)
    setSending(false)

    if (!error) {
      navigate('/login', { state: { registered: true } })
    } else if (error.code === 'email_taken') {
      setFieldErrors({ email: error.message })
    } else {
      setFieldErrors(error.fields ?? {})
      setFormError(error.message)
    }
  }

  return (
    <main className="mx-auto max-w-lg p-4 sm:my-6 sm:rounded sm:border sm:border-slate-300 sm:p-6">
      <h1 className="text-2xl font-semibold text-slate-900">Create an account</h1>
      <p className="mt-1 text-slate-600">For patients</p>
      {/* noValidate: the API's messages are shown instead of the browser's. */}
      <form onSubmit={handleSubmit} noValidate>
        {FIELDS.map((field) => (
          <Field key={field.name} {...field} error={fieldErrors[field.name]} />
        ))}
        <p role="alert" className={formError ? 'mt-4 text-red-700' : ''}>
          {formError}
        </p>
        <div className="mt-6 flex flex-wrap items-center gap-6">
          <button
            type="submit"
            disabled={sending}
            className="rounded bg-blue-700 px-4 py-2 text-white hover:bg-blue-800 disabled:opacity-50"
          >
            {sending ? 'Creating account…' : 'Create Account'}
          </button>
          <Link to="/login" className="text-blue-700 underline">
            Back to log in
          </Link>
        </div>
      </form>
    </main>
  )
}
