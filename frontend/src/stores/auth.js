import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import * as accountsApi from '@/api/accounts'
import { dropForeignAiKey, removeAiKey } from '@/api/aiKey'
import { onUnauthorized } from '@/api/client'
import { AUTH_TOKEN_STORAGE_KEY, clearSession, currentToken, currentUserId, rememberUser, saveSession } from '@/api/session'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(currentToken())
  const user = ref(null)
  const isExpired = ref(false)
  const isAuthenticated = computed(() => Boolean(token.value))
  let restoring = null

  function setAuth(nextToken, nextUser = null) {
    token.value = nextToken || ''
    user.value = nextUser
    isExpired.value = false
    if (token.value) {
      saveSession(token.value, nextUser?.id)
    } else {
      clearSession()
    }
    // 로그아웃하면 AI 키가 지워지고, 비밀번호를 바꿔 토큰만 새로 받으면 남는다.
    dropForeignAiKey()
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
        if (token.value !== requested) return
        user.value = data
        if (currentToken() === requested) rememberUser(requested, data.id)
        dropForeignAiKey()
      })
      // 401은 onUnauthorized가 처리한다. 연결 실패라면 토큰을 유지하고 다음 이동 때 다시 시도한다.
      .catch(() => {})
      .finally(() => {
        restoring = null
      })
    return restoring
  }

  // 다른 탭에서 로그아웃하거나 비밀번호나 계정을 바꾸면 이 탭도 맞춘다.
  function followOtherTab() {
    const next = currentToken()
    if (next === token.value) return
    dropForeignAiKey()
    if (user.value && next && currentUserId() !== user.value.id) {
      // 앞사람의 화면과 메모리에 남은 내용을 함께 비운다.
      window.location.reload()
      return
    }
    token.value = next
    isExpired.value = false
    if (!next) user.value = null
    else if (!user.value) restore()
  }
  window.addEventListener('storage', (event) => {
    // key가 null이면 저장소를 통째로 비운 것이다.
    if (event.key === AUTH_TOKEN_STORAGE_KEY || event.key === null) followOtherTab()
  })
  // 멈춰 있던 탭은 위의 알림을 놓칠 수 있다.
  document.addEventListener('visibilitychange', () => document.hidden || followOtherTab())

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
