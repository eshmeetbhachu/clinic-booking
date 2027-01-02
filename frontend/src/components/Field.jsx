/** A labelled input with its own error message, or a hint when there is no error. */
export default function Field({ name, label, hint, error, ...inputProps }) {
  const message = error ?? hint
  return (
    <div className="mt-4">
      <label htmlFor={name} className="block text-slate-900">
        {label}
      </label>
      <input
        id={name}
        name={name}
        aria-invalid={Boolean(error)}
        aria-describedby={message ? `${name}-message` : undefined}
        className={`mt-1 w-full rounded border px-3 py-2 ${error ? 'border-red-700' : 'border-slate-400'}`}
        {...inputProps}
      />
      {message && (
        <p
          id={`${name}-message`}
          className={`mt-1 text-sm ${error ? 'text-red-700' : 'text-slate-600'}`}
        >
          {message}
        </p>
      )}
    </div>
  )
}
