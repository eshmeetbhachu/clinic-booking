import { NavLink, useLocation, useNavigate } from 'react-router'
import { clearSession, getSession } from '../session.js'

// Each story adds the link for its own page.
const LINKS = {
  patient: [
    { to: '/doctors', label: 'Doctors' },
    { to: '/appointments', label: 'My Appointments' },
  ],
  staff: [{ to: '/schedule', label: 'Daily Schedule' }],
}

export default function Header() {
  const navigate = useNavigate()
  useLocation() // re-reads the session whenever the page changes
  const session = getSession()

  function logOut() {
    clearSession()
    navigate('/login')
  }

  return (
    <header className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2 border-b border-slate-300 bg-slate-100 px-6 py-4">
      <p className="text-lg font-semibold text-slate-900">
        Clinic Booking{session?.role === 'staff' && ' · Staff'}
      </p>
      {session && (
        <nav className="flex flex-wrap items-center gap-6">
          {LINKS[session.role].map(({ to, label }) => (
            <NavLink key={to} to={to} className="text-slate-900 aria-[current=page]:underline">
              {label}
            </NavLink>
          ))}
          <button type="button" onClick={logOut} className="cursor-pointer text-slate-900">
            Log out
          </button>
        </nav>
      )}
    </header>
  )
}
