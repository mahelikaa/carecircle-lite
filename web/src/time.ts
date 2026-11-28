export function formatTime(iso: string, timeZone: string): string {
  return new Intl.DateTimeFormat('en-IN', {
    hour: 'numeric',
    minute: '2-digit',
    timeZone,
  }).format(new Date(iso))
}

export function formatShortDate(iso: string, timeZone: string): string {
  return new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short', timeZone }).format(
    new Date(iso),
  )
}

export function localDay(iso: string, timeZone: string): string {
  return new Intl.DateTimeFormat('en-CA', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    timeZone,
  }).format(new Date(iso))
}

export function formatDate(isoDate: string): string {
  return new Intl.DateTimeFormat('en-IN', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    timeZone: 'UTC',
  }).format(new Date(`${isoDate}T12:00:00Z`))
}

export function todayAt(hhmm: string): string {
  const [hours, minutes] = hhmm.split(':').map(Number)
  const due = new Date()
  due.setHours(hours, minutes, 0, 0)
  return due.toISOString()
}

export function nextFullHour(): string {
  const now = new Date()
  const next = new Date(now)
  next.setHours(now.getHours() + 1, 0, 0, 0)
  if (next.getDate() !== now.getDate()) return '23:59'
  return `${String(next.getHours()).padStart(2, '0')}:00`
}
