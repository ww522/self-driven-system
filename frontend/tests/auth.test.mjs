import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import ts from 'typescript'

const values = new Map()
globalThis.localStorage = { getItem: key => values.get(key) ?? null, setItem: (key, value) => values.set(key, value), removeItem: key => values.delete(key) }
const source = readFileSync(new URL('../src/auth.ts', import.meta.url), 'utf8')
const javascript = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2022 } }).outputText
const auth = await import(`data:text/javascript;base64,${Buffer.from(javascript).toString('base64')}`)

test('Persist only token and remove it on logout', () => {
  auth.saveSession({ token: 'test-token', username: 'admin', expires_at: '2030-01-01' })
  assert.equal(auth.getToken(), 'test-token')
  assert.deepEqual([...values.values()], ['test-token'])
  auth.clearSession()
  assert.equal(auth.getToken(), null)
})

test('Login redirects remain within this app', () => {
  assert.equal(auth.loginDestination('/goals/5?mode=list'), '/goals/5?mode=list')
  for (const bad of ['https://evil.test', '//evil.test', '/\\evil.test', '/login?redirect=/login', null, ['//evil']]) {
    assert.equal(auth.loginDestination(bad), '/')
  }
})
