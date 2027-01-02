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

/** The request options for sending JSON. */
function postJson(body) {
  return {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }
}

/** Call the API as the logged-in user. Ends the session if the API no longer accepts it. */
async function requestAsUser(path, options = {}) {
  const token = getSession()?.token
  const headers = { ...options.headers }
  if (token) headers.Authorization = `Bearer ${token}`
  const result = await request(path, { ...options, headers })
  if (result.error?.code === 'not_logged_in') endSession(token)
  return result
}

/** Create a patient account. */
export function register({ name, email, password }) {
  return request('/auth/register', postJson({ name, email, password }))
}

/** Log in a patient or staff member. The data is { token, role }. */
export function logIn({ email, password }) {
  return request('/auth/login', postJson({ email, password }))
}

/** All doctors, by name. The data is a list of { id, name, specialisation }. */
export function getDoctors() {
  return requestAsUser('/doctors')
}

/** The start times of a doctor's free slots on a date (YYYY-MM-DD). */
export function getSlots(doctorId, date) {
  return requestAsUser(`/doctors/${doctorId}/slots?date=${date}`)
}

/** Book a slot for the logged-in patient. */
export function bookAppointment({ doctorId, startTime }) {
  return requestAsUser('/appointments', postJson({ doctor_id: doctorId, start_time: startTime }))
}

/** The patient's upcoming appointments, soonest first: a list of { id, start_time, doctor }. */
export function getMyAppointments() {
  return requestAsUser('/appointments/mine')
}

/** Cancel one of the patient's upcoming appointments. */
export function cancelAppointment(id) {
  return requestAsUser(`/appointments/${id}/cancel`, { method: 'POST' })
}

/**
 * For staff: every appointment on a date (YYYY-MM-DD), in time order.
 * The data is a list of { id, start_time, status, doctor, patient }.
 */
export function getDayAppointments(date) {
  return requestAsUser(`/appointments?date=${date}`)
}
