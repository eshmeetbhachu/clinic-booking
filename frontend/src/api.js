const API_URL = import.meta.env.VITE_API_URL

/** True if the API answers its health check, false for any failure. */
export async function isApiReachable() {
  // Without this, the request would go to the frontend's own server.
  if (!API_URL) {
    console.error('VITE_API_URL is not set. See frontend/.env.example.')
    return false
  }
  try {
    const response = await fetch(`${API_URL}/health`)
    const body = await response.json()
    return response.ok && body.status === 'ok'
  } catch {
    return false
  }
}
