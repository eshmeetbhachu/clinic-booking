import { Link } from 'react-router'
import { getMyAppointments } from '../api.js'
import { formatDay, formatTime } from '../clinicTime.js'
import LoadError from '../components/LoadError.jsx'
import { useLoad } from '../hooks/useLoad.js'

const HEADINGS = ['Date', 'Time', 'Doctor', 'Specialisation']

export default function MyAppointments() {
  const { result, reload } = useLoad(getMyAppointments)

  return (
    <main className="mx-auto max-w-4xl p-4 sm:p-6">
      <h1 className="text-2xl font-semibold text-slate-900">My upcoming appointments</h1>
      {!result && (
        <p role="status" className="mt-4 text-slate-600">
          Loading appointments…
        </p>
      )}
      {result?.error && (
        <LoadError what="your appointments" error={result.error} onRetry={reload} />
      )}
      {result?.data && <AppointmentList appointments={result.data} />}
    </main>
  )
}

function AppointmentList({ appointments }) {
  if (appointments.length === 0) {
    return (
      <p className="mt-4 text-slate-600">
        You have no upcoming appointments.{' '}
        <Link to="/doctors" className="text-blue-700 underline">
          Book one
        </Link>
      </p>
    )
  }
  return (
    <>
      <p className="mt-1 text-slate-600">Soonest first</p>
      <table className="mt-4 w-full text-left text-slate-900">
        <thead className="bg-slate-100">
          <tr>
            {HEADINGS.map((heading) => (
              <th key={heading} scope="col" className="px-2 py-2 sm:px-3">
                {heading}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {appointments.map(({ id, start_time: startTime, doctor }) => (
            <tr key={id} className="border-b border-slate-300">
              <td className="px-2 py-3 sm:px-3">{formatDay(startTime)}</td>
              <td className="px-2 py-3 sm:px-3">{formatTime(startTime)}</td>
              <td className="px-2 py-3 sm:px-3">{doctor.name}</td>
              <td className="px-2 py-3 sm:px-3">{doctor.specialisation}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  )
}
