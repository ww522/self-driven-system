export type TimeRange = 'near' | 'month' | 'year' | 'three' | 'all'
export interface DateBounds { min: string; max: string }
const DAY = 86_400_000

/** 只用 UTC 日期算日差，避免浏览器时区/DST 把同一日期投影成不同位置。 */
export function dateNumber(value: string): number { return Date.parse(`${value}T00:00:00Z`) / DAY }
export function dateString(value: number): string { return new Date(value * DAY).toISOString().slice(0, 10) }

export function createTimeScale(today: string, range: TimeRange, visibleWidth: number, bounds: DateBounds | null) {
  const now = dateNumber(today)
  const windows = { near: [-45, 180], month: [-7, 30], year: [-30, 365], three: [-90, 1095] }
  const window = windows[range === 'all' ? 'near' : range]
  const start = range === 'all' && bounds ? dateNumber(bounds.min) - 30 : now + window[0]
  const end = range === 'all' && bounds ? dateNumber(bounds.max) + 30 : now + window[1]
  const days = end - start
  const density = days <= 45 ? 10 : days <= 400 ? 3 : 1.2
  const width = Math.max(visibleWidth, days * density)
  const x = (value: string) => (dateNumber(value) - start) / days * width
  const contains = (value: string) => dateNumber(value) >= start && dateNumber(value) <= end
  const ticks: { date: string; label: string; x: number }[] = []
  if (days <= 45) {
    for (let day = start; day <= end; day += 7) {
      const value = dateString(day)
      ticks.push({ date: value, label: `${Number(value.slice(5, 7))}/${Number(value.slice(8, 10))}`, x: x(value) })
    }
  } else {
    const cursor = new Date(start * DAY)
    cursor.setUTCDate(1)
    if (days > 400) cursor.setUTCMonth(Math.floor(cursor.getUTCMonth() / 3) * 3)
    const step = days <= 400 ? 1 : 3
    while (cursor.getTime() / DAY < start) cursor.setUTCMonth(cursor.getUTCMonth() + step)
    while (cursor.getTime() / DAY <= end) {
      const value = cursor.toISOString().slice(0, 10)
      const month = cursor.getUTCMonth() + 1
      const label = days > 400 ? `${cursor.getUTCFullYear()} Q${Math.ceil(month / 3)}`
        : month === 1 ? `${cursor.getUTCFullYear()}·1` : `${month}月`
      ticks.push({ date: value, label, x: x(value) })
      cursor.setUTCMonth(cursor.getUTCMonth() + step)
    }
  }
  return { start: dateString(start), end: dateString(end), width, days, x, contains, ticks,
    todayX: contains(today) ? x(today) : null }
}
