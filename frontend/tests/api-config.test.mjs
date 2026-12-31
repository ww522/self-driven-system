import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import ts from 'typescript'

const source = readFileSync(new URL('../src/platform/api-config.ts', import.meta.url), 'utf8')
const javascript = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2022 } }).outputText
const { resolveApiConfig } = await import(`data:text/javascript;base64,${Buffer.from(javascript).toString('base64')}`)
const native = (configuredUrl, allowInsecure = false) => resolveApiConfig({ native: true, allowInsecure, configuredUrl })

test('Web retains same-origin /api and explicit relative prefixes', () => {
  assert.equal(resolveApiConfig({ native: false, allowInsecure: false }).baseUrl, '/api')
  assert.equal(resolveApiConfig({ native: false, allowInsecure: false, configuredUrl: '/api/' }).baseUrl, '/api')
})

test('Unconfigured native shells block requests rather than contacting the phone localhost', () => {
  assert.equal(native('').baseUrl, null)
  assert.ok(native('').error)
  assert.equal(native('/api').baseUrl, null)
  assert.equal(native('//example.org/api').baseUrl, null)
})

test('Native release accepts public HTTPS endpoints and rejects insecure or loopback destinations', () => {
  assert.equal(native(' https://api.example.org/api/// ').baseUrl, 'https://api.example.org/api')
  for (const value of ['http://example.org/api', 'https://localhost/api', 'https://127.0.0.1/api', 'https://10.0.2.2/api', 'javascript:alert(1)', 'not-a-url']) {
    assert.equal(native(value).baseUrl, null, value)
  }
})

test('Only the explicit debug build permits HTTP emulator/LAN development endpoints', () => {
  assert.equal(native('http://10.0.2.2:8000/api', true).baseUrl, 'http://10.0.2.2:8000/api')
  assert.equal(native('http://192.0.2.10:8000/api', true).baseUrl, 'http://192.0.2.10:8000/api')
})

test('Credentials, tokens and fragments cannot silently enter compiled API addresses or error messages', () => {
  for (const value of ['https://user:password@example.org/api', 'https://example.org/api?token=secret', 'https://example.org/api#secret']) {
    const result = native(value)
    assert.equal(result.baseUrl, null)
    assert.ok(!result.error.includes('secret') && !result.error.includes('password'))
  }
})
