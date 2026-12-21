import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { AUTH_TOKEN_STORAGE_KEY } from '@/api/client'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem(AUTH_TOKEN_STORAGE_KEY) || '')
  const user = ref(null)
  const isAuthenticated = computed(() => Boolean(token.value))

  function setAuth(nextToken, nextUser = null) {
    token.value = nextToken || ''
    user.value = nextUser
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
    token.value = ''
    user.value = null
    localStorage.removeItem(AUTH_TOKEN_STORAGE_KEY)
  }

  return {
    token,
    user,
    isAuthenticated,
    setAuth,
    setUser,
    clearAuth,
  }
})
