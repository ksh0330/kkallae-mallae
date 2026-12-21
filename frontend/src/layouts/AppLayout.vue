<script setup>
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
</script>

<template>
  <div class="layout-shell">
    <header class="layout-header">
      <div class="layout-header-inner">
        <RouterLink to="/" class="brand">DepVerdict</RouterLink>
        <nav class="nav-links" aria-label="주요 메뉴">
          <RouterLink to="/">대시보드</RouterLink>
          <RouterLink to="/projects">프로젝트</RouterLink>
          <RouterLink to="/packages">패키지 탐색</RouterLink>
          <RouterLink to="/community">커뮤니티</RouterLink>
        </nav>
        <div class="auth-links">
          <template v-if="authStore.isAuthenticated">
            <span class="user-label">{{ authStore.user?.username }}</span>
          </template>
          <template v-else>
            <RouterLink to="/login">로그인</RouterLink>
            <RouterLink to="/register">회원가입</RouterLink>
          </template>
        </div>
      </div>
    </header>

    <main class="layout-main">
      <slot />
    </main>

    <footer class="layout-footer">
      <div class="layout-footer-inner">
        <p class="disclaimer">
          DepVerdict · 알려진 취약점 없음은 안전성 보증이 아니며, 수정 버전은 호환성이 보장되지 않은 후보입니다.
        </p>
      </div>
    </footer>
  </div>
</template>

<style scoped>
.layout-shell {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.layout-header {
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}

.layout-header-inner {
  max-width: var(--max-width);
  margin: 0 auto;
  padding: 0.85rem 1.25rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
}

.brand {
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--color-text);
}

.nav-links,
.auth-links {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.nav-links a.router-link-active,
.auth-links a.router-link-active {
  font-weight: 700;
}

.layout-main {
  flex: 1;
  width: 100%;
  max-width: var(--max-width);
  margin: 0 auto;
  padding: 1.5rem 1.25rem;
}

.layout-footer {
  border-top: 1px solid var(--color-border);
  background: var(--color-surface);
}

.layout-footer-inner {
  max-width: var(--max-width);
  margin: 0 auto;
  padding: 0.85rem 1.25rem;
}

.disclaimer {
  margin: 0;
  font-size: 0.82rem;
  color: var(--color-text-muted);
}
</style>
