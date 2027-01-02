import { Link } from 'react-router'
import { getDoctors } from '../api.js'
import LoadError from '../components/LoadError.jsx'
import { useLoad } from '../hooks/useLoad.js'

export default function Doctors() {
  const { result, reload } = useLoad(getDoctors)

  return (
    <main className="mx-auto max-w-4xl p-4 sm:p-6">
      <h1 className="text-2xl font-semibold text-slate-900">Doctors</h1>
      <p className="mt-1 text-slate-600">Choose a doctor to see their free slots</p>
      {!result && (
        <p role="status" className="mt-4 text-slate-600">
          Loading doctors…
        </p>
      )}
      {result?.error && <LoadError what="doctors" error={result.error} onRetry={reload} />}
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
          <th scope="col" className="px-3 py-2">
            <span className="sr-only">Book</span>
          </th>
        </tr>
      </thead>
      <tbody>
        {doctors.map((doctor) => (
          <tr key={doctor.id} className="border-b border-slate-300">
            <td className="px-3 py-3">{doctor.name}</td>
            <td className="px-3 py-3">{doctor.specialisation}</td>
            <td className="px-3 py-3">
              <Link
                to={`/doctors/${doctor.id}/book`}
                aria-label={`Book with ${doctor.name}`}
                className="rounded bg-blue-700 px-4 py-2 text-white hover:bg-blue-800"
              >
                Book
              </Link>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
