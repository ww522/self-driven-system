import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import ts from 'typescript'

async function load(relativePath) {
  const source = readFileSync(new URL(relativePath, import.meta.url), 'utf8')
  const javascript = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2022 },
  }).outputText
  return import(`data:text/javascript;base64,${Buffer.from(javascript).toString('base64')}`)
}
const { createTimeScale, dateNumber } = await load('../src/composables/timeScale.ts')
const { dateLabel } = await load('../src/types/goals.ts')
const { enterTimelineFullscreen, exitTimelineFullscreen } = await load('../src/platform/fullscreen.ts')

test('Leap day and year boundaries use calendar-day differences', () => {
  assert.equal(dateNumber('2028-03-01') - dateNumber('2028-02-28'), 2)
  assert.equal(dateNumber('2027-01-01') - dateNumber('2026-12-31'), 1)
  const scale = createTimeScale('2028-02-29', 'month', 320, null)
  assert.equal(scale.days, 37)
  assert.ok(Math.abs(scale.x('2028-03-01') - scale.x('2028-02-29') - scale.width / scale.days) < 1e-10)
})

test('Width changes preserve date fractions and linear projection', () => {
  const small = createTimeScale('2026-10-28', 'near', 300, null)
  const large = createTimeScale('2026-10-28', 'near', 1500, null)
  assert.equal(small.x(small.start), 0)
  assert.equal(large.x(large.end), large.width)
  assert.ok(Math.abs(small.x('2027-01-01') / small.width - large.x('2027-01-01') / large.width) < 1e-12)
  assert.ok(small.x('2030-01-01') > small.width)
  assert.equal(small.contains('2030-01-01'), false)
})

test('All range includes data and margin without stretching the default range', () => {
  const bounds = { min: '2026-01-01', max: '2030-12-31' }
  const normal = createTimeScale('2026-10-28', 'near', 320, bounds)
  const all = createTimeScale('2026-10-28', 'all', 320, bounds)
  assert.equal(normal.days, 225)
  assert.ok(all.contains(bounds.min) && all.contains(bounds.max))
  assert.ok(all.ticks.every(tick => /Q[1-4]/.test(tick.label)))
  const empty = createTimeScale('2026-10-28', 'all', 320, null)
  assert.equal(empty.start, normal.start)
  assert.equal(empty.end, normal.end)
})

test('Ticks switch between weekly/monthly/quarterly and today can be outside historical data', () => {
  const week = createTimeScale('2026-10-28', 'month', 320, null)
  assert.ok(week.ticks.every(tick => tick.label.includes('/')))
  const month = createTimeScale('2026-10-28', 'year', 320, null)
  assert.ok(month.ticks.some(tick => tick.label === '2027·1'))
  const historic = createTimeScale('2030-01-01', 'all', 320, { min: '2020-01-01', max: '2020-02-01' })
  assert.equal(historic.todayX, null)
  assert.equal(historic.x(historic.end), historic.width)
})

test('Month/quarter labels preserve source precision rather than inventing an exact date', () => {
  assert.equal(dateLabel('2030-12-31', 'quarter'), '2030 年第 4 季度')
  assert.equal(dateLabel('2028-02-29', 'month'), '2028 年 2 月')
  assert.equal(dateLabel(null, 'none'), '日期未定')
})

test('Unsupported or rejected fullscreen uses window fallback, successful entry uses browser', async () => {
  assert.equal(await enterTimelineFullscreen({}), 'window')
  assert.equal(await enterTimelineFullscreen({ requestFullscreen: async () => { throw new Error('denied') } }), 'window')
  assert.equal(await enterTimelineFullscreen({ requestFullscreen: async () => {} }), 'browser')
})

test('Fullscreen exit only exits the element owned by this view', async () => {
  let exits = 0
  const own = {}
  globalThis.document = { fullscreenElement: null, exitFullscreen: async () => { exits += 1 } }
  await exitTimelineFullscreen(own)
  assert.equal(exits, 0)
  document.fullscreenElement = own
  await exitTimelineFullscreen(own)
  assert.equal(exits, 1)
})
