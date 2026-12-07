const TIME_ZONE = 'Asia/Tomsk'

const dayMonth = new Intl.DateTimeFormat('ru-RU', { timeZone: TIME_ZONE, day: 'numeric', month: 'long' })
const weekday = new Intl.DateTimeFormat('ru-RU', { timeZone: TIME_ZONE, weekday: 'short' })
const hourMinute = new Intl.DateTimeFormat('ru-RU', { timeZone: TIME_ZONE, hour: '2-digit', minute: '2-digit' })
const plural = new Intl.PluralRules('ru-RU')

export function formatDate(iso: string): string {
  const date = new Date(iso)
  return `${dayMonth.format(date)}, ${weekday.format(date)}`
}

export function formatTimeRange(startIso: string, endIso: string): string {
  return `${hourMinute.format(new Date(startIso))}–${hourMinute.format(new Date(endIso))}`
}

// Раскладывает ISO-момент времени на дату и время по Томску (для полей <input type="date/time">),
// а не в часовом поясе браузера.
export function tomskDateTimeParts(iso: string): { date: string, time: string } {
  const parts = new Intl.DateTimeFormat('en-US', {
    timeZone: TIME_ZONE,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  }).formatToParts(new Date(iso))
  const get = (type: string) => parts.find(p => p.type === type)?.value ?? '00'
  return {
    date: `${get('year')}-${get('month')}-${get('day')}`,
    time: `${get('hour')}:${get('minute')}`,
  }
}

// Собирает дату и время по Томску (UTC+7, без перехода на летнее/зимнее) обратно в ISO-момент.
export function fromTomskParts(date: string, time: string): string {
  return `${date}T${time}:00+07:00`
}

export function formatDateTime(iso: string): string {
  const date = new Date(iso)
  return `${dayMonth.format(date)}, ${hourMinute.format(date)}`
}

export function seatsLabel(free: number): string {
  if (free <= 0) return 'мест нет'
  const word = { one: 'место', few: 'места', many: 'мест', other: 'места' }[plural.select(free)] ?? 'мест'
  return `осталось ${free} ${word}`
}
