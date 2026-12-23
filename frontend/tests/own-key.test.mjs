// 내 AI 키가 다른 사람에게 보이거나 보내지지 않는지, 화면 표시와 실제로 쓰는 키가 같은지 확인한다. 키는 모두 가짜다.
// 실행: npm test (설치가 더 필요한 도구는 없다. 화면과 같은 방식으로 파일을 읽으려고 Vite를 쓴다.)
import assert from 'node:assert/strict'
import { after, before, beforeEach, test } from 'node:test'
import { createPinia, setActivePinia } from 'pinia'
import { createServer } from 'vite'

const KEY = 'sk-fake-key-for-test-1234'
const ME = { id: 1, username: 'first' }
const OTHER = { id: 2, username: 'second' }

function makeStorage() {
  const values = new Map()
  return {
    getItem: (name) => values.get(name) ?? null,
    setItem: (name, value) => values.set(name, String(value)),
    removeItem: (name) => values.delete(name),
    clear: () => values.clear(),
  }
}

// 여러 탭이 함께 쓰는 localStorage. 탭마다 모듈을 새로 읽고 sessionStorage를 따로 준다.
const shared = makeStorage()
let vite
let sent
let answer

before(async () => {
  vite = await createServer({ appType: 'custom', logLevel: 'error', server: { middlewareMode: true, hmr: false, ws: false } })
})
after(() => vite.close())
beforeEach(() => {
  shared.clear()
  sent = []
  answer = () => ({})
})

async function openTab(session = makeStorage(), href = 'http://localhost:5173/') {
  const listeners = {}
  const tab = { session, reloads: 0 }
  globalThis.localStorage = shared
  globalThis.sessionStorage = session
  globalThis.window = {
    addEventListener: (name, run) => (listeners[name] = run),
    location: { href, reload: () => (tab.reloads += 1) },
  }
  globalThis.document = { hidden: false, addEventListener: (name, run) => (listeners[name] = run) }
  vite.moduleGraph.invalidateAll()
  const { useAuthStore, ...modules } = await vite.ssrLoadModule('/tests/tab.js')
  Object.assign(tab, modules)
  tab.client.defaults.adapter = async (config) => {
    sent.push(config)
    const { status = 200, data = {}, network } = answer(config)
    if (network) throw Object.assign(new Error('network'), { config })
    const response = { status, data, config, headers: {} }
    if (status >= 400) throw Object.assign(new Error('http'), { config, response })
    return response
  }
  setActivePinia(createPinia())
  tab.auth = useAuthStore()
  // 다른 탭에서 토큰이 바뀌면 브라우저가 이 탭에 알린다.
  tab.notify = () => listeners.storage({ key: tab.store.AUTH_TOKEN_STORAGE_KEY })
  tab.wake = () => listeners.visibilitychange()
  return tab
}

const own = (extra) => ({ provider: 'openai', model: 'gpt-6-luna', key: KEY, owner: ME.id, checked: true, ...extra })
const keyOf = (config) => config.headers['X-AI-Key']
const failed = (status, code) => () => ({ status, data: { error: { code, message: code } } })
// 다른 탭의 로그인. 이 탭에는 아직 알리지 않는다.
const signInElsewhere = (tab, token, user) => tab.store.saveSession(token, user.id)

async function signedIn() {
  const tab = await openTab()
  tab.auth.setAuth('token-1', ME)
  tab.keys.saveAiKey(own())
  return tab
}

test('내 키는 AI를 부르는 요청과 연결 확인에만 실린다', async () => {
  const tab = await signedIn()
  await tab.ai.suggestProjects('장보기')
  await tab.ai.checkAiKey(tab.keys.aiKey.value)
  assert.deepEqual(sent.filter(keyOf).map((config) => config.url), ['/ai/project-ideas/', '/ai/key-check/'])
  assert.ok(sent.some((config) => config.url === '/ai/usage/' && !keyOf(config)))
})

test('HTTPS가 아니면 내 키를 보내지도 저장하지도 않고, 이 컴퓨터 안에서는 쓸 수 있다', async () => {
  const cases = [
    ['http://192.168.0.5:5173/', 'http://127.0.0.1:8000/api', false],
    ['http://localhost:5173/', 'http://api.example.com/api', false],
    ['http://localhost.evil.test/', 'https://api.example.com/api', false],
    ['https://app.example.com/', 'https://api.example.com/api', true],
    ['https://app.example.com/', '/api', true],
    ['http://localhost:5173/', 'http://127.0.0.1:8000/api', true],
  ]
  for (const [page, api, allowed] of cases) {
    const tab = await openTab(makeStorage(), page)
    tab.client.defaults.baseURL = api
    tab.auth.setAuth('token-1', ME)
    sent = []
    const result = await tab.ai.registerAiKey(own())
    assert.equal(result.saved, allowed, `${page} ${api}`)
    assert.equal(sent.some(keyOf), allowed)
    if (allowed) continue
    assert.match(result.message, /HTTPS/)
    tab.keys.saveAiKey(own())
    await assert.rejects(tab.ai.suggestProjects('장보기'), { code: 'AI_KEY_HTTPS' })
    assert.ok(!sent.some((config) => config.url === '/ai/project-ideas/'))
  }
})

test('다른 사람이 로그인하면 알림을 받기 전이라도 AI 호출과 연결 확인을 보내지 않고 키를 지운다', async () => {
  for (const call of [
    (tab) => tab.ai.suggestProjects('장보기'),
    (tab) => tab.ai.checkAiKey(tab.keys.aiKey.value),
  ]) {
    const tab = await signedIn()
    signInElsewhere(tab, 'token-2', OTHER)
    sent = []
    await assert.rejects(call(tab), { code: 'AI_KEY_OWNER' })
    assert.deepEqual(sent.filter((config) => config.url !== '/ai/usage/'), [])
    assert.equal(tab.keys.aiKey.value, null)
    assert.equal(tab.session.getItem('depverdict_ai_key'), null)
  }
})

test('다른 탭에서 계정이 바뀌면 키를 지우고 화면을 새로 연다', async () => {
  const tab = await signedIn()
  signInElsewhere(tab, 'token-2', OTHER)
  tab.notify()
  assert.equal(tab.keys.aiKey.value, null)
  assert.equal(tab.reloads, 1)
})

test('다른 탭에서 로그아웃하면 이 탭도 로그아웃하고 키를 지운다', async () => {
  for (const event of ['notify', 'wake']) {
    const tab = await signedIn()
    tab.store.clearSession()
    tab[event]()
    assert.equal(tab.keys.aiKey.value, null)
    assert.equal(tab.session.getItem('depverdict_ai_key'), null)
    assert.equal(tab.auth.isAuthenticated, false)
    assert.equal(tab.reloads, 0)
  }
})

test('다른 탭에서 비밀번호를 바꿔도 내 키 표시와 실제로 쓰는 키가 같다', async () => {
  const tab = await signedIn()
  signInElsewhere(tab, 'token-1-new', ME)
  for (const notify of [() => {}, tab.notify]) {
    notify()
    sent = []
    assert.ok(tab.keys.aiKey.value)
    await tab.ai.suggestProjects('장보기')
    assert.equal(keyOf(sent[0]), KEY)
    assert.equal(sent[0].headers.Authorization, 'Token token-1-new')
  }
  assert.equal(tab.auth.token, 'token-1-new')
  assert.equal(tab.reloads, 0)
})

test('이 탭에서 비밀번호를 바꾸면 키가 남고, 로그아웃하면 지워진다', async () => {
  const tab = await signedIn()
  tab.auth.setAuth('token-1-new', ME)
  assert.ok(tab.keys.aiKey.value)
  tab.auth.clearAuth()
  assert.equal(tab.keys.aiKey.value, null)
})

test('새로고침하면 내 키는 남고, 남의 키나 주인을 모르는 키는 지운다', async () => {
  const tab = await signedIn()
  assert.ok((await openTab(tab.session)).keys.aiKey.value)
  tab.session.setItem('depverdict_ai_key', JSON.stringify(own({ owner: 'token-1' })))
  assert.equal((await openTab(tab.session)).keys.aiKey.value, null)
  tab.session.setItem('depverdict_ai_key', JSON.stringify(own()))
  signInElsewhere(tab, 'token-2', OTHER)
  assert.equal((await openTab(tab.session)).keys.aiKey.value, null)
  assert.equal(tab.session.getItem('depverdict_ai_key'), null)
})

test('저장할 때 연결을 확인하고 앞뒤 빈칸을 지운다', async () => {
  const tab = await signedIn()
  tab.keys.removeAiKey()
  const result = await tab.ai.registerAiKey(own({ key: `  ${KEY}\n` }))
  assert.deepEqual(result, { saved: true, checked: true, message: '' })
  assert.equal(keyOf(sent[0]), KEY)
  assert.deepEqual(tab.keys.aiKey.value, own())
})

test('틀린 키는 저장하지 않고 쓰던 키를 그대로 둔다', async () => {
  const tab = await signedIn()
  for (const [status, code] of [[503, 'AI_KEY_INVALID'], [503, 'AI_KEY_MODEL'], [400, 'AI_KEY_INVALID'], [429, 'THROTTLED']]) {
    answer = failed(status, code)
    const result = await tab.ai.registerAiKey(own({ key: 'sk-fake-wrong-key-9999' }))
    assert.equal(result.saved, false, code)
    assert.equal(tab.keys.aiKey.value.key, KEY)
  }
})

test('통신 문제로 확인하지 못한 키는 아직 확인하지 않은 키로 저장한다', async () => {
  for (const fail of [() => ({ network: true }), failed(503, 'AI_TIMEOUT'), failed(503, 'AI_UNAVAILABLE')]) {
    const tab = await signedIn()
    tab.keys.removeAiKey()
    answer = fail
    const result = await tab.ai.registerAiKey(own())
    assert.equal(result.saved, true)
    assert.ok(result.message)
    assert.equal(tab.keys.aiKey.value.checked, false)
  }
})

test('확인하는 사이에 계정이 바뀌면 저장하지 않는다', async () => {
  const tab = await signedIn()
  tab.keys.removeAiKey()
  answer = () => {
    signInElsewhere(tab, 'token-2', OTHER)
    return {}
  }
  assert.equal((await tab.ai.registerAiKey(own())).saved, false)
  assert.equal(tab.keys.aiKey.value, null)
})

test('서버에 GMS 키가 없어도 내 키가 있으면 쓰고, 관리자가 끄면 쓰지 않는다', async () => {
  const cases = [
    [{ enabled: false, own_key_enabled: true }, true, false],
    [{ enabled: true, own_key_enabled: true }, true, true],
    [{ enabled: false, own_key_enabled: false }, false, false],
  ]
  for (const [data, withKey, withoutKey] of cases) {
    const tab = await signedIn()
    answer = () => ({ data })
    await tab.ai.refreshAiUsage()
    assert.equal(tab.ai.aiUsage.value.enabled, withKey)
    assert.equal(await tab.ai.isExplanationEnabled(), withKey)
    tab.keys.removeAiKey()
    assert.equal(await tab.ai.isExplanationEnabled(), withoutKey)
  }
})
