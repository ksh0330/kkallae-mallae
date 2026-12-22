<script setup>
import { ref } from 'vue'
import { useRoute } from 'vue-router'
import { BRAND_NAME } from '@/brand'
import BrandLogo from '@/components/BrandLogo.vue'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const authStore = useAuthStore()
const isLoggingOut = ref(false)

const navItems = [
  { label: '대시보드', to: '/' },
  { label: '프로젝트', to: '/projects' },
  { label: '패키지', to: '/packages' },
  { label: '커뮤니티', to: '/community' },
]

function isCurrent(to) {
  if (route.path === to) return true
  return to !== '/' && route.path.startsWith(`${to}/`)
}

// 로그아웃 후 /login 이동은 라우터가 처리한다.
async function logout() {
  isLoggingOut.value = true
  try {
    await authStore.logout()
  } finally {
    isLoggingOut.value = false
  }
}
</script>

<template>
  <div class="app">
    <header class="topbar">
      <div class="topbar__in">
        <RouterLink to="/" class="brand">
          <BrandLogo />
        </RouterLink>
        <nav class="nav" aria-label="주요 메뉴">
          <RouterLink
            v-for="item in navItems"
            :key="item.to"
            :to="item.to"
            :aria-current="isCurrent(item.to) ? 'page' : undefined"
          >
            {{ item.label }}
          </RouterLink>
        </nav>
        <div class="account">
          <template v-if="authStore.isAuthenticated">
            <span class="account__name" :title="authStore.user?.username">{{ authStore.user?.username }}</span>
            <button type="button" class="account__item" :disabled="isLoggingOut" @click="logout">로그아웃</button>
          </template>
          <template v-else>
            <RouterLink to="/login" class="account__item">로그인</RouterLink>
            <RouterLink to="/register" class="account__item">회원가입</RouterLink>
          </template>
        </div>
      </div>
    </header>

    <main class="page">
      <slot />
    </main>

    <footer class="footer">
      <p class="footer__in small muted">
        {{ BRAND_NAME }} · 알려진 취약점 없음은 안전성 보증이 아니며, 수정 버전은 호환성이 보장되지 않은 후보입니다.
      </p>
    </footer>
  </div>
</template>
