<script setup>
import { useRoute } from 'vue-router'
import { BRAND_NAME } from '@/brand'
import BrandLogo from '@/components/BrandLogo.vue'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const authStore = useAuthStore()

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
          <span v-if="authStore.isAuthenticated" class="account__name">{{ authStore.user?.username }}</span>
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
