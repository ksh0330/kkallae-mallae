import axios from 'axios'
import { aiKey, aiKeyHeaders } from './aiKey'
import { currentToken } from './session'
import { markAwake, markUnknown, waitForServer, wakeOptions } from './wake'

const baseURL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api'

const apiClient = axios.create({
  baseURL,
  timeout: Number(import.meta.env.VITE_API_TIMEOUT_MS) || 15000,
  headers: {
    'Content-Type': 'application/json',
  },
})

wakeOptions.url = `${baseURL}/health/`

let handleUnauthorized = null

// 보낸 토큰이 거부되었을 때 실행할 동작을 등록한다.
export function onUnauthorized(handler) {
  handleUnauthorized = handler
}

const isRead = (config) => (config.method ?? 'get').toLowerCase() === 'get'

function stop(code, notice) {
  return Object.assign(new Error(notice), { code, notice })
}

// 가입이나 글쓰기처럼 내용을 바꾸는 요청은 서버가 답하는 것을 확인한 뒤 한 번만 보낸다.
// 보낸 뒤에 실패하면 처리됐는지 알 수 없으므로 자동으로 다시 보내지 않는다.
async function waitBeforeWrite(config) {
  const before = currentToken()
  if (!(await waitForServer())) {
    throw stop('SERVER_ASLEEP', '서버가 아직 준비되지 않아 요청을 보내지 않았습니다. 잠시 후 다시 시도하세요.')
  }
  // 기다리는 동안 다른 탭에서 계정이 바뀌면 그 사람의 이름으로 보내지 않는다.
  if (!config.skipAuth && currentToken() !== before) {
    throw stop('ACCOUNT_CHANGED', '로그인 상태가 변경되어 요청을 보내지 않았습니다. 다시 시도하세요.')
  }
}

// DRF TokenAuthentication 헤더 자동 첨부
apiClient.interceptors.request.use(async (config) => {
  // 읽는 요청은 바로 보내고, 확인은 안내를 띄우려고 함께 시작한다.
  if (isRead(config)) waitForServer()
  else if (!config.skipWake) await waitBeforeWrite(config)
  const token = currentToken()
  if (token && !config.skipAuth) {
    config.headers.Authorization = `Token ${token}`
  }
  // AI를 부르는 요청(config.aiKey)에만 사용자의 키를 싣는다. 객체를 주면 저장 전의 값을 확인한다.
  const own = config.aiKey === true ? aiKey.value : config.aiKey
  if (own) Object.assign(config.headers, aiKeyHeaders(own, config.baseURL))
  return config
})

// 로그인·가입 요청(skipAuth)의 401은 화면에서 직접 처리한다.
apiClient.interceptors.response.use((response) => {
  markAwake()
  return response
}, async (error) => {
  if (error.response) markAwake()
  // 읽는 요청은 다시 보내도 바뀌는 것이 없어, 서버가 깨어나면 한 번 더 보낸다.
  if (error.code === 'ERR_NETWORK' && wakeOptions.isOn) {
    markUnknown()
    if (isRead(error.config) && !error.config.isRetry && (await waitForServer())) {
      return apiClient.request({ ...error.config, isRetry: true })
    }
  }
  const sent = error.config?.headers?.Authorization
  const current = currentToken()
  // 늦게 도착한 예전 토큰의 401이 새 로그인을 지우지 않게 한다.
  if (error.response?.status === 401 && sent && sent === `Token ${current}`) {
    handleUnauthorized?.()
  }
  return Promise.reject(error)
})

export default apiClient
