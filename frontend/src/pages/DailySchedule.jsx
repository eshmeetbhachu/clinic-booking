import { useCallback, useState } from 'react'
import { getDayAppointments } from '../api.js'
import { clinicDate, formatTime } from '../clinicTime.js'
import DateField from '../components/DateField.jsx'
import LoadError from '../components/LoadError.jsx'
import { useLoad } from '../hooks/useLoad.js'

const STATUS_LABELS = {
  booked: 'booked',
  cancelled: 'cancelled',
  completed: 'completed',
  no_show: 'no-show',
}

export default function DailySchedule() {
  const [today] = useState(() => clinicDate())
  const [date, setDate] = useState(today) // null while it's incomplete

  return (
    <main className="mx-auto max-w-5xl p-4 sm:p-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Daily schedule</h1>
          <p className="mt-1 text-slate-600">All times are in clinic time</p>
        </div>
        <div className="w-full sm:w-64">
          <DateField label="Date" initialDate={today} onChange={setDate} />
        </div>
      </div>
      {date ? (
        <DayAppointments date={date} />
      ) : (
        <p className="mt-4 text-slate-600">Enter a full date to see its appointments.</p>
      )}
    </main>
  )
}

function DayAppointments({ date }) {
  const loadDay = useCallback(() => getDayAppointments(date), [date])
  const { result, reload } = useLoad(loadDay)

  if (!result) {
    return (
      <p role="status" className="mt-4 text-slate-600">
        Loading appointments…
      </p>
    )
  }
  if (result.error?.code === 'validation_error') {
    // The date is outside the API's limits. It would only fail again, so no Retry.
    return (
      <p role="alert" className="mt-4 text-red-700">
        Please choose a date between 2000 and 2100.
      </p>
    )
  }
  if (result.error) {
    return <LoadError what="the appointments" error={result.error} onRetry={reload} />
  }
  if (result.data.length === 0) {
    return <p className="mt-4 text-slate-600">No appointments on this day.</p>
  }
  return <AppointmentTable appointments={result.data} />
}

function AppointmentTable({ appointments }) {
  return (
    <table className="mt-4 w-full text-left text-slate-900">
      <thead className="bg-slate-100">
        <tr>
          <th scope="col" className="px-2 py-2 sm:px-3">
            Time
          </th>
          <th scope="col" className="px-2 py-2 sm:px-3">
            Doctor
          </th>
          <th scope="col" className="px-2 py-2 sm:px-3">
            Patient
          </th>
          {/* On a phone, the email is under the patient's name instead. */}
          <th scope="col" className="hidden px-3 py-2 sm:table-cell">
            Email
          </th>
          <th scope="col" className="px-2 py-2 sm:px-3">
            Status
          </th>
        </tr>
      </thead>
      <tbody>
        {appointments.map(({ id, start_time: startTime, status, doctor, patient }) => (
          <tr key={id} className="border-b border-slate-300">
            <td className="px-2 py-3 sm:px-3">{formatTime(startTime)}</td>
            <td className="px-2 py-3 sm:px-3">{doctor.name}</td>
            <td className="px-2 py-3 wrap-anywhere sm:px-3">
              {patient.name}
              <span className="block text-sm text-slate-600 sm:hidden">{patient.email}</span>
            </td>
            <td className="hidden px-3 py-3 wrap-anywhere sm:table-cell">{patient.email}</td>
            <td className="px-2 py-3 whitespace-nowrap sm:px-3">{STATUS_LABELS[status]}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
