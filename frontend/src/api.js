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

/** True if the API answers its health check, false for any failure. */
export async function isApiReachable() {
  try {
    const response = await fetch(apiUrl('/health'))
    const body = await response.json()
    return response.ok && body.status === 'ok'
  } catch {
    return false
  }
}

/**
 * Send JSON to the API. Resolves to { data } on success, or to
 * { error: { code, message, fields } } on failure. Never throws.
 */
async function post(path, body) {
  try {
    const response = await fetch(apiUrl(path), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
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

/** Create a patient account. */
export function register({ name, email, password }) {
  return post('/auth/register', { name, email, password })
}
