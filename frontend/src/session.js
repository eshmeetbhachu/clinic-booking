// The login session, kept in sessionStorage so it ends when the tab closes (D10).
// It decides which pages to show; the API checks the token on every request.
const KEY = 'session'

const SESSION_ENDED = 'session-ended'

const HOME_PAGES = { patient: '/appointments', staff: '/schedule' }

/** When a token expires, in milliseconds. */
function expiryOf(token) {
  const payload = token.split('.')[1].replaceAll('-', '+').replaceAll('_', '/')
  return JSON.parse(atob(payload)).exp * 1000
}

/** Returns false if the session can't be used: storage is blocked, or the clock is wrong. */
export function saveSession({ token, role }) {
  try {
    sessionStorage.setItem(KEY, JSON.stringify({ token, role }))
  } catch {
    return false
  }
  return getSession() !== null
}

export function clearSession() {
  sessionStorage.removeItem(KEY)
}

/** The session as { token, role }, or null if logged out, expired or unreadable. */
export function getSession() {
  try {
    const session = JSON.parse(sessionStorage.getItem(KEY))
    const valid = session.role in HOME_PAGES && expiryOf(session.token) > Date.now()
    return valid ? session : null
  } catch {
    return null
  }
}

/**
 * Log out because the API refused this token, and tell the page guard.
 * Does nothing if the user has logged in again since, with a newer token.
 */
export function endSession(token) {
  const session = getSession()
  if (session && session.token !== token) return
  clearSession()
  window.dispatchEvent(new Event(SESSION_ENDED))
}

/** Calls the listener when the API ends the session. Returns a function that stops it. */
export function onSessionEnded(listener) {
  window.addEventListener(SESSION_ENDED, listener)
  return () => window.removeEventListener(SESSION_ENDED, listener)
}

/** The first page for the logged-in user, or the login page. */
export function homePage() {
  const session = getSession()
  return session ? HOME_PAGES[session.role] : '/login'
}
