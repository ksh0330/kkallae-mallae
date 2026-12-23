<script setup>
import { ref } from 'vue'
import { useRoute } from 'vue-router'
import { BRAND_NAME } from '@/brand'
import AppToast from '@/components/AppToast.vue'
import BrandLogo from '@/components/BrandLogo.vue'
import ExternalLink from '@/components/ExternalLink.vue'
import LoginDialog from '@/components/LoginDialog.vue'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const authStore = useAuthStore()
const isLoggingOut = ref(false)

// 로그인하지 않아도 같은 메뉴를 보여준다. 로그인이 필요한 메뉴는 누르면 그 자리에서 안내한다.
const navItems = [
  { label: '홈', to: '/' },
  { label: '패키지 검색', to: '/packages' },
  { label: '내 프로젝트', to: '/projects', needsLogin: true },
  { label: '커뮤니티', to: '/community' },
  { label: '.gitignore', to: '/gitignore' },
]
const loginDialog = ref(null)

function guide(event, item) {
  if (!item.needsLogin || authStore.isAuthenticated) return
  event.preventDefault()
  loginDialog.value.open()
}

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
            @click.capture="guide($event, item)"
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
            <RouterLink to="/register" class="account__item account__join">회원가입</RouterLink>
          </template>
        </div>
      </div>
    </header>

    <main class="page" tabindex="-1">
      <slot />
    </main>

    <footer class="footer">
      <div class="footer__in">
        <div class="footer__about">
          <p class="footer__brand">{{ BRAND_NAME }}</p>
          <p>Python 패키지를 설치하기 전에 팀이 함께 확인하고 정하는 곳입니다.</p>
        </div>
        <nav aria-label="하단 메뉴">
          <h2>메뉴</h2>
          <ul>
            <li v-for="item in navItems" :key="item.to">
              <RouterLink :to="item.to" @click.capture="guide($event, item)">{{ item.label }}</RouterLink>
            </li>
            <li><RouterLink to="/#how">사용 방법</RouterLink></li>
            <li v-if="authStore.isAuthenticated"><RouterLink to="/ai-usage">AI 사용 한도</RouterLink></li>
          </ul>
        </nav>
        <div>
          <h2>데이터 출처</h2>
          <ul>
            <li><ExternalLink href="https://pypi.org">PyPI 패키지 정보</ExternalLink></li>
            <li><ExternalLink href="https://osv.dev">OSV 알려진 취약점</ExternalLink></li>
            <li><ExternalLink href="https://github.com/github/gitignore">.gitignore 템플릿</ExternalLink></li>
          </ul>
        </div>
        <p class="footer__note lines">
          <span>알려진 취약점이 없어도 안전을 보장하지는 않습니다. </span>
          <span>수정 버전은 후보이며, 지금 코드와 맞는지는 직접 확인해야 합니다. </span>
        </p>
        <p class="footer__copy"><span>만든 사람 하연주 · 김승현</span><span>© 2026 {{ BRAND_NAME }}. All rights reserved.</span></p>
      </div>
    </footer>
    <LoginDialog ref="loginDialog" text="프로젝트는 로그인하면 만들고 볼 수 있습니다." to="/projects" />
    <AppToast />
  </div>
</template>
