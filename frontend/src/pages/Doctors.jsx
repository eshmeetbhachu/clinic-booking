import { useEffect, useState } from 'react'
import { getDoctors } from '../api.js'

export default function Doctors() {
  const [result, setResult] = useState(null) // null while loading
  const [attempt, setAttempt] = useState(1)

  useEffect(() => {
    let ignore = false
    getDoctors().then((loaded) => {
      if (!ignore) setResult(loaded)
    })
    return () => {
      ignore = true
    }
  }, [attempt])

  function retry() {
    setResult(null)
    setAttempt(attempt + 1)
  }

  return (
    <main className="mx-auto max-w-4xl p-4 sm:p-6">
      <h1 className="text-2xl font-semibold text-slate-900">Doctors</h1>
      {!result && (
        <p role="status" className="mt-4 text-slate-600">
          Loading doctors…
        </p>
      )}
      {result?.error && (
        <div role="alert" className="mt-4">
          <p className="text-red-700">Couldn&apos;t load doctors. {result.error.message}</p>
          <button
            type="button"
            onClick={retry}
            className="mt-4 rounded bg-blue-700 px-4 py-2 text-white hover:bg-blue-800"
          >
            Retry
          </button>
        </div>
      )}
      {result?.data && <DoctorList doctors={result.data} />}
    </main>
  )
}

function DoctorList({ doctors }) {
  if (doctors.length === 0) {
    return <p className="mt-4 text-slate-600">No doctors are available right now.</p>
  }
  return (
    <table className="mt-4 w-full text-left text-slate-900">
      <thead className="bg-slate-100">
        <tr>
          <th scope="col" className="px-3 py-2">
            Doctor
          </th>
          <th scope="col" className="px-3 py-2">
            Specialisation
          </th>
        </tr>
      </thead>
      <tbody>
        {doctors.map((doctor) => (
          <tr key={doctor.id} className="border-b border-slate-300">
            <td className="px-3 py-3">{doctor.name}</td>
            <td className="px-3 py-3">{doctor.specialisation}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
