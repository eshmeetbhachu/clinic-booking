// Dates and times in the clinic's timezone, whatever the device is set to.
const CLINIC_TZ = 'Asia/Kolkata'
const DAY = 24 * 60 * 60 * 1000

/** A clinic date as YYYY-MM-DD: today, or a number of days ahead. */
export function clinicDate(daysAhead = 0) {
  // India has no clock changes, so every day is 24 hours.
  const parts = new Intl.DateTimeFormat('en-GB', {
    timeZone: CLINIC_TZ,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).formatToParts(new Date(Date.now() + daysAhead * DAY))
  const { year, month, day } = Object.fromEntries(parts.map(({ type, value }) => [type, value]))
  return `${year}-${month}-${day}`
}

/** For example "11:00". */
export function formatTime(startTime) {
  return new Date(startTime).toLocaleTimeString('en-GB', {
    timeZone: CLINIC_TZ,
    hour: '2-digit',
    minute: '2-digit',
  })
}

/** For example "Mon 4 Jan". */
export function formatDay(startTime) {
  return new Date(startTime).toLocaleDateString('en-GB', {
    timeZone: CLINIC_TZ,
    weekday: 'short',
    day: 'numeric',
    month: 'short',
  })
}
