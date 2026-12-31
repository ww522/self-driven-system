import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import ts from 'typescript'

const source = readFileSync(new URL('../src/composables/useCreateIntent.ts', import.meta.url), 'utf8')
const javascript = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2022 },
}).outputText.replace("from 'vue'", `from '${import.meta.resolve('vue')}'`)
const { useCreateIntent } = await import(`data:text/javascript;base64,${Buffer.from(javascript).toString('base64')}`)

function memoryStorage() {
  const values = new Map()
  Object.defineProperty(globalThis, 'sessionStorage', { configurable: true, value: {
    getItem: key => values.get(key) || null,
    setItem: (key, value) => values.set(key, value),
    removeItem: key => values.delete(key),
  } })
  return values
}

test('Unconfirmed create restores exact key/payload after reload and never adopts edited retries', () => {
  memoryStorage()
  const form = { title: '原请求', target_date: null }
  const first = useCreateIntent('goal').prepare(form)
  assert.match(first.key, /^[0-9a-f-]{36}$/)
  form.title = '界面后续改动'
  const recovered = useCreateIntent('goal')
  assert.deepEqual(recovered.pending.value, { key: first.key, payload: { title: '原请求', target_date: null } })
  assert.deepEqual(recovered.prepare({ title: '重试不准另建' }), recovered.pending.value)
})

test('Network/5xx errors retain intent; definite input rejection permits correction', () => {
  memoryStorage()
  const intent = useCreateIntent('goal')
  const first = intent.prepare({ title: '重试' })
  for (const error of [new Error('offline'), { response: { status: 500 } }]) {
    intent.rejected(error)
    assert.equal(intent.pending.value.key, first.key)
  }
  intent.rejected({ response: { status: 422 } })
  assert.equal(intent.pending.value, null)
  assert.notEqual(intent.prepare({ title: '已修正' }).key, first.key)
})

test('Saved intents clear, independent goals do not share node request keys', () => {
  memoryStorage()
  const one = useCreateIntent('milestone-1')
  const two = useCreateIntent('milestone-2')
  const first = one.prepare({ title: 'A' })
  const second = two.prepare({ title: 'B' })
  assert.notEqual(first.key, second.key)
  one.clear()
  assert.equal(useCreateIntent('milestone-1').pending.value, null)
  assert.equal(useCreateIntent('milestone-2').pending.value.key, second.key)
})

test('Storage unavailable preserves current-page intent and reports its persistence boundary', () => {
  Object.defineProperty(globalThis, 'sessionStorage', { configurable: true, value: {
    getItem: () => null, setItem: () => { throw new Error('storage blocked') }, removeItem: () => {},
  } })
  const intent = useCreateIntent('goal')
  const first = intent.prepare({ title: '当前页面' })
  assert.equal(intent.prepare({ title: '重试' }).key, first.key)
  assert.match(intent.storageWarning.value, /仅保留在当前页面/)
})
