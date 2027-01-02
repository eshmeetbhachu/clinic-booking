/** Says what couldn't be loaded and why, with a Retry button. */
export default function LoadError({ what, error, onRetry }) {
  return (
    <div role="alert" className="mt-4">
      <p className="text-red-700">
        Couldn&apos;t load {what}. {error.message}
      </p>
      <button
        type="button"
        onClick={onRetry}
        className="mt-4 rounded bg-blue-700 px-4 py-2 text-white hover:bg-blue-800"
      >
        Retry
      </button>
    </div>
  )
}
