import { Link, useLocation } from 'react-router'

/** Placeholder: CB-4 adds the login form. */
export default function Login() {
  const registered = useLocation().state?.registered

  return (
    <main className="mx-auto max-w-lg p-4 sm:p-6">
      <h1 className="text-2xl font-semibold text-slate-900">Log in</h1>
      {registered && (
        <p role="status" className="mt-4 font-medium text-green-700">
          Account created.
        </p>
      )}
      <p className="mt-4">
        <Link to="/register" className="text-blue-700 underline">
          Create a new account
        </Link>
      </p>
    </main>
  )
}
