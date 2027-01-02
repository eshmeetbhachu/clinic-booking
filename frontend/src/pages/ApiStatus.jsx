import { useEffect, useState } from 'react'
import { isApiReachable } from '../api.js'

const MESSAGES = {
  checking: { text: 'Checking the API…', style: 'text-slate-600' },
  reachable: { text: 'API is reachable', style: 'text-green-700' },
  unreachable: { text: 'API is not reachable', style: 'text-red-700' },
}

export default function ApiStatus() {
  const [status, setStatus] = useState('checking')

  useEffect(() => {
    let ignore = false
    isApiReachable().then((reachable) => {
      if (!ignore) setStatus(reachable ? 'reachable' : 'unreachable')
    })
    return () => {
      ignore = true
    }
  }, [])

  async function retry() {
    setStatus('checking')
    setStatus((await isApiReachable()) ? 'reachable' : 'unreachable')
  }

  const { text, style } = MESSAGES[status]

  return (
    <main className="mx-auto max-w-md p-6">
      <h1 className="text-2xl font-semibold text-slate-900">Clinic Booking</h1>
      <p role="status" className={`mt-4 font-medium ${style}`}>
        {text}
      </p>
      <button
        type="button"
        onClick={retry}
        disabled={status === 'checking'}
        className="mt-4 rounded bg-blue-700 px-4 py-2 text-white hover:bg-blue-800 disabled:opacity-50"
      >
        Retry
      </button>
    </main>
  )
}
