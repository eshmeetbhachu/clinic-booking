import { endSession, getSession } from './session.js'

const API_URL = import.meta.env.VITE_API_URL

/** The full address of an API path. Throws if the API address is not set. */
function apiUrl(path) {
  // Without this, the request would go to the frontend's own server.
  if (!API_URL) {
    console.error('VITE_API_URL is not set. See frontend/.env.example.')
    throw new Error('VITE_API_URL is not set')
  }
  return `${API_URL}${path}`
}

/**
 * Call the API. Resolves to { data } on success, or to
 * { error: { code, message, fields } } on failure. Never throws.
 */
async function request(path, options) {
  try {
    const response = await fetch(apiUrl(path), options)
    const data = await response.json()
    return response.ok ? { data } : { error: data }
  } catch {
    return {
      error: {
        code: 'unreachable',
        message: "We couldn't reach the clinic. Please check your connection and try again.",
      },
    }
  }
}

/** Send JSON to a public endpoint. */
function post(path, body) {
  return request(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

/** Get data as the logged-in user. Ends the session if the API no longer accepts it. */
async function getAsUser(path) {
  const token = getSession()?.token
  const headers = token ? { Authorization: `Bearer ${token}` } : {}
  const result = await request(path, { headers })
  if (result.error?.code === 'not_logged_in') endSession(token)
  return result
}

/** Create a patient account. */
export function register({ name, email, password }) {
  return post('/auth/register', { name, email, password })
}

/** Log in a patient or staff member. The data is { token, role }. */
export function logIn({ email, password }) {
  return post('/auth/login', { email, password })
}

/** All doctors, by name. The data is a list of { id, name, specialisation }. */
export function getDoctors() {
  return getAsUser('/doctors')
}
