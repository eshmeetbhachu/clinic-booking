import { Navigate } from 'react-router'
import { getSession, homePage } from '../session.js'

/** Shows a page only to the given role. The API does its own checks as well. */
export default function RequireRole({ role, children }) {
  const session = getSession()
  if (!session) {
    return <Navigate to="/login" replace state={{ message: 'Please log in to continue.' }} />
  }
  if (session.role !== role) return <Navigate to={homePage()} replace />
  return children
}
