import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'
import { cancelAppointment, getMyAppointments } from '../api.js'
import { formatDay, formatTime } from '../clinicTime.js'
import LoadError from '../components/LoadError.jsx'
import { useLoad } from '../hooks/useLoad.js'

/** For example "Mon 4 Jan · 11:00 with Dr. Mehta". */
function describe({ start_time: startTime, doctor }) {
  return `${formatDay(startTime)} · ${formatTime(startTime)} with ${doctor.name}`
}

export default function MyAppointments() {
  const { result, reload } = useLoad(getMyAppointments)
  const [toCancel, setToCancel] = useState(null) // the appointment in the dialog
  const [sending, setSending] = useState(false)
  const [outcome, setOutcome] = useState(null) // { cancelled } or { error }
  const heading = useRef(null)

  // The Cancel button that was clicked may disappear, so move focus to the heading.
  // It waits for the dialog to go, because nothing behind an open dialog can take focus.
  useEffect(() => {
    if (outcome) heading.current.focus()
  }, [outcome])

  function askToCancel(appointment) {
    setOutcome(null)
    setToCancel(appointment)
  }

  async function confirmCancel() {
    setSending(true)
    const { error } = await cancelAppointment(toCancel.id)
    setSending(false)
    setToCancel(null)
    setOutcome(error ? { error } : { cancelled: true })
    // With no answer from the API, keep the list so that it can be tried again.
    if (error?.code !== 'unreachable') reload()
  }

  return (
    <main className="mx-auto max-w-4xl p-4 sm:p-6">
      <h1
        ref={heading}
        tabIndex={-1}
        className="text-2xl font-semibold text-slate-900 outline-none"
      >
        My upcoming appointments
      </h1>
      <div role="status">
        {outcome?.cancelled && (
          <p className="mt-4 font-medium text-green-700">Appointment cancelled.</p>
        )}
      </div>
      <div role="alert">
        {outcome?.error && <p className="mt-4 text-red-700">{outcome.error.message}</p>}
      </div>
      {!result && (
        <p role="status" className="mt-4 text-slate-600">
          Loading appointments…
        </p>
      )}
      {result?.error && (
        <LoadError what="your appointments" error={result.error} onRetry={reload} />
      )}
      {result?.data && <AppointmentList appointments={result.data} onCancel={askToCancel} />}
      {toCancel && (
        <CancelDialog
          appointment={toCancel}
          sending={sending}
          onConfirm={confirmCancel}
          onClose={() => setToCancel(null)}
        />
      )}
    </main>
  )
}

function AppointmentList({ appointments, onCancel }) {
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
            <th scope="col" className="px-2 py-2 sm:px-3">
              Date
            </th>
            <th scope="col" className="px-2 py-2 sm:px-3">
              Time
            </th>
            <th scope="col" className="px-2 py-2 sm:px-3">
              Doctor
            </th>
            {/* On a phone, the specialisation is under the doctor's name instead. */}
            <th scope="col" className="hidden px-3 py-2 sm:table-cell">
              Specialisation
            </th>
            <th scope="col" className="px-2 py-2 sm:px-3">
              <span className="sr-only">Cancel</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {appointments.map((appointment) => {
            const { id, start_time: startTime, doctor } = appointment
            return (
              <tr key={id} className="border-b border-slate-300">
                <td className="px-2 py-3 sm:px-3">{formatDay(startTime)}</td>
                <td className="px-2 py-3 sm:px-3">{formatTime(startTime)}</td>
                <td className="px-2 py-3 sm:px-3">
                  {doctor.name}
                  <span className="block text-sm text-slate-600 sm:hidden">
                    {doctor.specialisation}
                  </span>
                </td>
                <td className="hidden px-3 py-3 sm:table-cell">{doctor.specialisation}</td>
                <td className="px-2 py-3 sm:px-3">
                  <button
                    type="button"
                    onClick={() => onCancel(appointment)}
                    aria-label={`Cancel ${describe(appointment)}`}
                    className="rounded border border-slate-400 px-3 py-2 hover:bg-slate-100"
                  >
                    Cancel
                  </button>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </>
  )
}

/** Asks before cancelling. While the request is being sent, it stays open. */
function CancelDialog({ appointment, sending, onConfirm, onClose }) {
  const dialog = useRef(null)
  const keepButton = useRef(null)

  useEffect(() => {
    const element = dialog.current
    element.showModal()
    // So that holding or repeating Enter on the Cancel button can't confirm by accident.
    keepButton.current.focus()
    return () => element.close()
  }, [])

  // Browsers let a second Esc close a dialog whatever the page says, so open it again.
  function handleClose() {
    if (dialog.current?.open) return // closed and opened again, as StrictMode does
    if (sending) dialog.current?.showModal()
    else onClose()
  }

  return (
    <dialog
      ref={dialog}
      aria-labelledby="cancel-title"
      aria-describedby="cancel-details"
      onCancel={(event) => {
        if (sending) event.preventDefault()
      }}
      onClose={handleClose}
      className="m-auto w-full max-w-md rounded border border-slate-400 bg-white p-6 text-slate-900 backdrop:bg-black/40"
    >
      <h2 id="cancel-title" className="text-lg font-semibold">
        Cancel this appointment?
      </h2>
      <p id="cancel-details" className="mt-2">
        {describe(appointment)}
      </p>
      <div className="mt-4 flex flex-wrap gap-3">
        <button
          type="button"
          onClick={onConfirm}
          disabled={sending}
          className="rounded bg-blue-700 px-4 py-2 text-white hover:bg-blue-800 disabled:opacity-50"
        >
          {sending ? 'Cancelling…' : 'Yes, cancel'}
        </button>
        <button
          ref={keepButton}
          type="button"
          // Closing it this way returns focus to the button that opened it.
          onClick={() => dialog.current.close()}
          disabled={sending}
          className="rounded border border-slate-400 px-4 py-2 hover:bg-slate-100 disabled:opacity-50"
        >
          Keep it
        </button>
      </div>
    </dialog>
  )
}
