import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router'
import { logIn } from '../api.js'
import Field from '../components/Field.jsx'
import { getSession, homePage, saveSession } from '../session.js'

export default function Login() {
  const navigate = useNavigate()
  const message = useLocation().state?.message
  const [fieldErrors, setFieldErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [sending, setSending] = useState(false)

  if (getSession()) return <Navigate to={homePage()} replace />

  async function handleSubmit(event) {
    event.preventDefault()
    const details = Object.fromEntries(new FormData(event.currentTarget))
    setFieldErrors({})
    setFormError('')

    setSending(true)
    const { data, error } = await logIn(details)
    setSending(false)

    if (error) {
      setFieldErrors(error.fields ?? {})
      setFormError(error.message)
      return
    }
    if (!saveSession(data)) {
      setFormError(
        "We couldn't keep you logged in. Check that your device's date and time are correct and that your browser allows site data, then try again.",
      )
      return
    }
    navigate(homePage(), { replace: true })
  }

  return (
    <main className="mx-auto max-w-lg p-4 sm:my-6 sm:rounded sm:border sm:border-slate-300 sm:p-6">
      <h1 className="text-2xl font-semibold text-slate-900">Log in</h1>
      <p className="mt-1 text-slate-600">Patients and staff</p>
      {message && (
        <p role="status" className="mt-4 font-medium text-slate-900">
          {message}
        </p>
      )}
      {/* noValidate: the API's messages are shown instead of the browser's. */}
      <form onSubmit={handleSubmit} noValidate>
        <Field
          name="email"
          label="Email"
          type="email"
          autoComplete="email"
          placeholder="you@example.com"
          error={fieldErrors.email}
        />
        <Field
          name="password"
          label="Password"
          type="password"
          autoComplete="current-password"
          error={fieldErrors.password}
        />
        <p role="alert" className={formError ? 'mt-4 text-red-700' : ''}>
          {formError}
        </p>
        <button
          type="submit"
          disabled={sending}
          className="mt-6 rounded bg-blue-700 px-4 py-2 text-white hover:bg-blue-800 disabled:opacity-50"
        >
          {sending ? 'Logging in…' : 'Log in'}
        </button>
      </form>
      <p className="mt-6">
        <Link to="/register" className="text-blue-700 underline">
          Create a new account
        </Link>
      </p>
    </main>
  )
}
