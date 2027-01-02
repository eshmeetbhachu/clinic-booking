import { useEffect, useState } from 'react'
import { Navigate } from 'react-router'
import { getSession, homePage, onSessionEnded } from '../session.js'

const CHECK_EVERY = 15 * 1000

/** Shows a page only to the given role. The API does its own checks as well. */
export default function RequireRole({ role, children }) {
  const [ended, setEnded] = useState(false)
  useEffect(() => onSessionEnded(() => setEnded(true)), [])

  // An open page must not keep showing patient details after the session expires.
  // Timers stop while a device sleeps, so it also checks when the page is shown again.
  useEffect(() => {
    function check() {
      if (!getSession()) setEnded(true)
    }
    const timer = setInterval(check, CHECK_EVERY)
    document.addEventListener('visibilitychange', check)
    window.addEventListener('focus', check)
    window.addEventListener('pageshow', check)
    return () => {
      clearInterval(timer)
      document.removeEventListener('visibilitychange', check)
      window.removeEventListener('focus', check)
      window.removeEventListener('pageshow', check)
    }
  }, [])

  const session = getSession()
  if (ended || !session) {
    return <Navigate to="/login" replace state={{ message: 'Please log in to continue.' }} />
  }
  if (session.role !== role) return <Navigate to={homePage()} replace />
  return children
}
