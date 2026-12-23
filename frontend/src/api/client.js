import axios from 'axios'
import { aiKey, aiKeyHeaders } from './aiKey'

export const AUTH_TOKEN_STORAGE_KEY = 'depverdict_auth_token'

const baseURL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api'

const apiClient = axios.create({
  baseURL,
  timeout: Number(import.meta.env.VITE_API_TIMEOUT_MS) || 15000,
  headers: {
    'Content-Type': 'application/json',
  },
})

let handleUnauthorized = null

// 보낸 토큰이 거부되었을 때 실행할 동작을 등록한다.
export function onUnauthorized(handler) {
  handleUnauthorized = handler
}

// DRF TokenAuthentication 헤더 자동 첨부
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem(AUTH_TOKEN_STORAGE_KEY)
  if (token && !config.skipAuth) {
    config.headers.Authorization = `Token ${token}`
  }
  // AI를 부르는 요청(config.aiKey)에만 사용자의 키를 싣는다. 객체를 주면 저장 전의 값을 확인한다.
  const own = config.aiKey === true ? aiKey.value?.owner === token && aiKey.value : config.aiKey
  if (own) Object.assign(config.headers, aiKeyHeaders(own))
  return config
})

// 로그인·가입 요청(skipAuth)의 401은 화면에서 직접 처리한다.
apiClient.interceptors.response.use(undefined, (error) => {
  const sent = error.config?.headers?.Authorization
  const current = localStorage.getItem(AUTH_TOKEN_STORAGE_KEY)
  // 늦게 도착한 예전 토큰의 401이 새 로그인을 지우지 않게 한다.
  if (error.response?.status === 401 && sent && sent === `Token ${current}`) {
    handleUnauthorized?.()
  }
  return Promise.reject(error)
})

export default apiClient
