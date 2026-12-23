import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import * as accountsApi from '@/api/accounts'
import { aiKey, removeAiKey, saveAiKey } from '@/api/aiKey'
import { AUTH_TOKEN_STORAGE_KEY, onUnauthorized } from '@/api/client'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem(AUTH_TOKEN_STORAGE_KEY) || '')
  const user = ref(null)
  const isExpired = ref(false)
  const isAuthenticated = computed(() => Boolean(token.value))
  let restoring = null

  function setAuth(nextToken, nextUser = null) {
    // 로그아웃하면 AI 키를 지운다. 비밀번호를 바꿔 토큰만 새로 받으면 키는 남긴다.
    if (!nextToken) removeAiKey()
    else if (aiKey.value && aiKey.value.owner === token.value) saveAiKey({ ...aiKey.value, owner: nextToken })
    token.value = nextToken || ''
    user.value = nextUser
    isExpired.value = false
    if (token.value) {
      localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, token.value)
    } else {
      localStorage.removeItem(AUTH_TOKEN_STORAGE_KEY)
    }
  }

  function setUser(nextUser) {
    user.value = nextUser
  }

  function clearAuth() {
    setAuth('')
  }

  async function login(credentials) {
    const { data } = await accountsApi.login(credentials)
    removeAiKey()
    setAuth(data.token, data.user)
  }

  async function register(values) {
    const { data } = await accountsApi.register(values)
    removeAiKey()
    setAuth(data.token, data.user)
  }

  // 서버 요청이 실패해도 이 브라우저에서는 로그아웃한다. /login 이동은 라우터가 처리한다.
  async function logout() {
    try {
      await accountsApi.logout()
    } catch {
      // 토큰이 이미 만료되었거나 서버에 연결할 수 없는 경우
    } finally {
      clearAuth()
    }
  }

  // 새로고침 후 저장된 토큰으로 사용자 정보를 되살린다.
  function restore() {
    if (!token.value || user.value) return Promise.resolve()
    const requested = token.value
    restoring ??= accountsApi
      .fetchMe()
      .then(({ data }) => {
        if (token.value === requested) user.value = data
      })
      // 401은 onUnauthorized가 처리한다. 연결 실패라면 토큰을 유지하고 다음 이동 때 다시 시도한다.
      .catch(() => {})
      .finally(() => {
        restoring = null
      })
    return restoring
  }

  onUnauthorized(() => {
    clearAuth()
    isExpired.value = true
  })

  return {
    token,
    user,
    isExpired,
    isAuthenticated,
    setAuth,
    setUser,
    clearAuth,
    login,
    register,
    logout,
    restore,
  }
})
