import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

// 인증 방식 확정 후 실제 로그인/로그아웃/프로필 조회 로직을 연결한다.
export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const isAuthenticated = computed(() => Boolean(user.value))

  function setUser(nextUser) {
    user.value = nextUser
  }

  function clearAuth() {
    user.value = null
  }

  return {
    user,
    isAuthenticated,
    setUser,
    clearAuth,
  }
})
