<script setup>
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { aiUsage, refreshAiUsage } from '@/api/ai'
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

// 화면을 옮길 때마다 AI 남은 횟수를 다시 본다.
watch(
  () => [route.path, authStore.token],
  () => (authStore.isAuthenticated ? refreshAiUsage() : (aiUsage.value = null)),
  { immediate: true },
)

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
            <RouterLink v-if="aiUsage?.enabled" :to="{ name: 'ai-usage' }" class="account__ai" :title="`AI를 ${aiUsage.remaining}번 더 쓸 수 있습니다`">
              AI {{ aiUsage.remaining }}<span class="sr-only">번 남음</span>
            </RouterLink>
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
        <div class="footer__row">
          <p class="footer__brand">{{ BRAND_NAME }}</p>
          <p>Python 프로젝트의 의존성을 분석하고 취약점에 대응합니다.</p>
        </div>
        <nav class="footer__links" aria-label="하단 메뉴">
          <RouterLink to="/#how">사용 방법</RouterLink>
          <RouterLink v-if="authStore.isAuthenticated" to="/ai-usage">AI 사용 한도</RouterLink>
          <ExternalLink href="https://pypi.org">PyPI</ExternalLink>
          <ExternalLink href="https://osv.dev">OSV</ExternalLink>
          <ExternalLink href="https://github.com/github/gitignore">gitignore 템플릿</ExternalLink>
          <ExternalLink href="https://lab.ssafy.com/yeondyu0219/final-pjt">저장소</ExternalLink>
        </nav>
        <details class="footer__note">
          <summary>분석 결과를 볼 때 알아둘 점</summary>
          <p>알려진 취약점이 없어도 안전을 보장하지는 않습니다. 수정 버전은 후보이며, 지금 코드와 맞는지는 직접 확인해야 합니다.</p>
        </details>
        <p class="footer__copy"><span>Vue 3 · Django REST Framework</span><span>© 2026 {{ BRAND_NAME }}</span></p>
      </div>
    </footer>
    <LoginDialog ref="loginDialog" text="프로젝트는 로그인하면 만들고 볼 수 있습니다." to="/projects" />
    <AppToast />
  </div>
</template>
