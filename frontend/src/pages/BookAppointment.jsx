import { useCallback, useState } from 'react'
import { Link, useParams } from 'react-router'
import { bookAppointment, getDoctors, getSlots } from '../api.js'
import { clinicDate, formatDay, formatTime } from '../clinicTime.js'
import LoadError from '../components/LoadError.jsx'
import { useLoad } from '../hooks/useLoad.js'

const MAX_DAYS_AHEAD = 30

export default function BookAppointment() {
  const { doctorId } = useParams()
  const { result, reload } = useLoad(getDoctors)
  const doctor = result?.data?.find(({ id }) => String(id) === doctorId)

  return (
    <main className="mx-auto max-w-4xl p-4 sm:p-6">
      <h1 className="text-2xl font-semibold text-slate-900">
        {doctor ? `Book with ${doctor.name}` : 'Book an appointment'}
      </h1>
      {!result && (
        <p role="status" className="mt-4 text-slate-600">
          Loading…
        </p>
      )}
      {result?.error && <LoadError what="the doctor" error={result.error} onRetry={reload} />}
      {result?.data && !doctor && (
        <p className="mt-4 text-slate-900">
          We couldn&apos;t find this doctor.{' '}
          <Link to="/doctors" className="text-blue-700 underline">
            See all doctors
          </Link>
        </p>
      )}
      {doctor && (
        <>
          <p className="mt-1 text-slate-600">{doctor.specialisation}</p>
          <BookingForm key={doctor.id} doctorId={doctor.id} />
        </>
      )}
    </main>
  )
}

function BookingForm({ doctorId }) {
  const [today] = useState(() => clinicDate())
  const [date, setDate] = useState(today) // null while it's incomplete
  const [sending, setSending] = useState(false)

  function chooseDate(event) {
    // Typing 2027 gives the years 0002, 0020 and 0202 on the way.
    const { value } = event.target
    setDate(value >= '1000' ? value : null)
  }

  return (
    <div className="mt-6 grid gap-6 sm:grid-cols-[16rem_1fr]">
      <div>
        <label htmlFor="date" className="block text-slate-900">
          Date (today up to {MAX_DAYS_AHEAD} days ahead)
        </label>
        {/* defaultValue, not value: React would reset the field while the user types. */}
        <input
          id="date"
          type="date"
          defaultValue={today}
          min={today}
          max={clinicDate(MAX_DAYS_AHEAD)}
          onChange={chooseDate}
          disabled={sending}
          className="mt-1 w-full rounded border border-slate-400 px-3 py-2"
        />
      </div>
      <div>
        <h2 className="text-slate-900">Free slots (30 minutes)</h2>
        {date ? (
          // The key starts afresh for each date, with nothing selected.
          <SlotPicker
            key={date}
            doctorId={doctorId}
            date={date}
            sending={sending}
            setSending={setSending}
          />
        ) : (
          <p className="mt-2 text-slate-600">Enter a full date to see its free slots.</p>
        )}
      </div>
    </div>
  )
}

function SlotPicker({ doctorId, date, sending, setSending }) {
  const [selected, setSelected] = useState(null)
  const [outcome, setOutcome] = useState(null) // { booked } or { error }
  const loadSlots = useCallback(() => getSlots(doctorId, date), [doctorId, date])
  const { result, reload } = useLoad(loadSlots)

  function chooseSlot(slot) {
    setSelected(slot)
    setOutcome(null)
  }

  async function confirm() {
    setSending(true)
    setOutcome(null)
    const { error } = await bookAppointment({ doctorId, startTime: selected })
    setSending(false)
    setOutcome(error ? { error } : { booked: true })
    // With no answer from the API, keep the choice so that it can be tried again.
    if (error?.code === 'unreachable') return
    setSelected(null)
    reload()
  }

  return (
    <>
      <Slots
        result={result}
        onRetry={reload}
        selected={selected}
        onSelect={chooseSlot}
        disabled={sending}
      />
      {selected && (
        <div className="mt-6 rounded border border-slate-300 p-4">
          <p className="text-slate-900">
            Selected:{' '}
            <strong>
              {formatDay(selected)} · {formatTime(selected)}
            </strong>
          </p>
          <button
            type="button"
            onClick={confirm}
            disabled={sending}
            className="mt-3 rounded bg-blue-700 px-4 py-2 text-white hover:bg-blue-800 disabled:opacity-50"
          >
            {sending ? 'Booking…' : 'Confirm booking'}
          </button>
        </div>
      )}
      <div role="status">
        {outcome?.booked && (
          <p className="mt-4 font-medium text-green-700">
            Booked. See it in{' '}
            <Link to="/appointments" className="underline">
              My Appointments
            </Link>
            .
          </p>
        )}
      </div>
      <div role="alert">
        {outcome?.error && <p className="mt-4 text-red-700">{outcome.error.message}</p>}
      </div>
    </>
  )
}

function Slots({ result, onRetry, selected, onSelect, disabled }) {
  if (!result) {
    return (
      <p role="status" className="mt-2 text-slate-600">
        Loading slots…
      </p>
    )
  }
  if (result.error) {
    // A date outside the limits would only fail again, so it gets no Retry.
    return ['past_time', 'too_far_ahead'].includes(result.error.code) ? (
      <p role="alert" className="mt-2 text-red-700">
        {result.error.message}
      </p>
    ) : (
      <LoadError what="the free slots" error={result.error} onRetry={onRetry} />
    )
  }
  if (result.data.length === 0) {
    return <p className="mt-2 text-slate-600">No free slots on this day. Try another date.</p>
  }
  return (
    <ul className="mt-2 flex flex-wrap gap-3">
      {result.data.map((slot) => (
        <li key={slot}>
          <button
            type="button"
            onClick={() => onSelect(slot)}
            aria-pressed={slot === selected}
            disabled={disabled}
            className="rounded border border-slate-400 px-4 py-2 text-slate-900 hover:bg-slate-100 disabled:opacity-50 aria-pressed:border-blue-700 aria-pressed:bg-blue-700 aria-pressed:text-white"
          >
            {formatTime(slot)}
          </button>
        </li>
      ))}
    </ul>
  )
}
