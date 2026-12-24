// 쉬던 서버가 깨어나는 동안 기다리고, 내용을 바꾸는 요청이 두 번 가지 않는지 확인한다. 실제 서버는 부르지 않는다.
import assert from 'node:assert/strict'
import { after, before, beforeEach, test } from 'node:test'
import { createServer } from 'vite'

let vite, client, wake, store
let sent, checks, awakeAfter, answer
const realFetch = globalThis.fetch
const values = new Map()

before(async () => {
  vite = await createServer({ appType: 'custom', logLevel: 'error', server: { middlewareMode: true, hmr: false, ws: false } })
  const storage = {
    getItem: (name) => values.get(name) ?? null,
    setItem: (name, value) => values.set(name, String(value)),
    removeItem: (name) => values.delete(name),
  }
  globalThis.localStorage = storage
  globalThis.sessionStorage = storage
  globalThis.window = { addEventListener() {}, location: { href: 'https://app.example.com/' } }
  globalThis.document = { hidden: false, addEventListener() {} }
  ;({ client, wake, store } = await vite.ssrLoadModule('/tests/tab.js'))
  globalThis.fetch = async () => {
    checks += 1
    if (checks <= awakeAfter) throw new TypeError('Failed to fetch')
    return { ok: true }
  }
  client.defaults.adapter = async (config) => {
    sent.push(config)
    if (answer(config) === 'network') throw Object.assign(new Error('network'), { config, code: 'ERR_NETWORK' })
    return { status: 200, data: {}, config, headers: {} }
  }
})
after(async () => {
  globalThis.fetch = realFetch
  await vite.close()
})
beforeEach(() => {
  values.clear()
  Object.assign(wake.wakeOptions, { isOn: true, gapMs: 5, limitMs: 400, noticeMs: 8 })
  wake.markUnknown()
  sent = []
  checks = 0
  awakeAfter = 0
  answer = () => 'ok'
})

test('가입 요청은 서버가 깨어난 뒤 한 번만 보낸다', async () => {
  awakeAfter = 5
  let wasShown = false
  const watching = setInterval(() => (wasShown ||= wake.isWaking.value), 1)
  const signup = client.post('/accounts/register/', {}, { skipAuth: true })
  await new Promise((resolve) => setTimeout(resolve, 12))
  assert.equal(sent.length, 0)
  await signup
  clearInterval(watching)
  assert.equal(sent.length, 1)
  assert.equal(checks, 6)
  assert.ok(wasShown)
  assert.equal(wake.isWaking.value, false)
})

test('보낸 뒤 연결이 끊긴 쓰기 요청은 다시 보내지 않는다', async () => {
  answer = () => 'network'
  await assert.rejects(client.post('/community/posts/', {}), { code: 'ERR_NETWORK' })
  assert.equal(sent.length, 1)
})

test('서버가 끝내 답하지 않으면 쓰기 요청을 보내지 않고 알린다', async () => {
  awakeAfter = Infinity
  wake.wakeOptions.limitMs = 30
  await assert.rejects(client.post('/community/posts/', {}), { code: 'SERVER_ASLEEP' })
  assert.equal(sent.length, 0)
})

test('읽기 요청은 깨어난 뒤 한 번만 더 보낸다', async () => {
  answer = () => (sent.length === 1 ? 'network' : 'ok')
  await client.get('/packages/')
  assert.equal(sent.length, 2)
  sent = []
  answer = () => 'network'
  await assert.rejects(client.get('/packages/'), { code: 'ERR_NETWORK' })
  assert.equal(sent.length, 2)
})

test('여러 요청이 함께 기다려도 확인은 한 번만 하고, 깨어 있으면 확인하지 않는다', async () => {
  await Promise.all([client.post('/a/', {}), client.post('/b/', {}), client.get('/c/')])
  assert.equal(checks, 1)
  await client.post('/d/', {})
  assert.equal(checks, 1)
  assert.equal(sent.length, 4)
})

test('기다리는 동안 다른 계정으로 바뀌면 보내지 않는다', async () => {
  store.saveSession('token-1', 1)
  awakeAfter = 3
  const writing = client.post('/community/posts/', {})
  await new Promise((resolve) => setTimeout(resolve, 2)) // 요청이 기다리기 시작한 뒤
  store.saveSession('token-2', 2)
  await assert.rejects(writing, { code: 'ACCOUNT_CHANGED' })
  assert.equal(sent.length, 0)
})

test('로그아웃은 기다리지 않고, 개발 서버에서는 확인하지 않는다', async () => {
  awakeAfter = Infinity
  await client.post('/accounts/logout/', null, { skipWake: true })
  assert.equal(sent.length, 1)
  wake.markUnknown()
  wake.wakeOptions.isOn = false
  checks = 0
  await client.post('/community/posts/', {})
  assert.equal(checks, 0)
})
