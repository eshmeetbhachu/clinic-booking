/**
 * A labelled date input. Calls onChange with the date as YYYY-MM-DD, or with
 * null while it is incomplete.
 */
export default function DateField({ label, initialDate, onChange, ...inputProps }) {
  function chooseDate(event) {
    // Typing 2027 gives the years 0002, 0020 and 0202 on the way.
    const { value } = event.target
    onChange(value >= '1000' ? value : null)
  }

  return (
    <div>
      <label htmlFor="date" className="block text-slate-900">
        {label}
      </label>
      {/* defaultValue, not value: React would reset the field while the user types. */}
      <input
        id="date"
        type="date"
        defaultValue={initialDate}
        onChange={chooseDate}
        className="mt-1 w-full rounded border border-slate-400 px-3 py-2"
        {...inputProps}
      />
    </div>
  )
}
