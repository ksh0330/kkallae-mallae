<script setup>
import { ref, useTemplateRef, watch } from 'vue'
import { useRoute } from 'vue-router'
import { aiUsage, refreshAiUsage } from '@/api/ai'
import { aiKey } from '@/api/aiKey'
import AiUsageSummary from '@/components/AiUsageSummary.vue'
import AppToast from '@/components/AppToast.vue'
import BrandLogo from '@/components/BrandLogo.vue'
import ExternalLink from '@/components/ExternalLink.vue'
import LoginDialog from '@/components/LoginDialog.vue'
import { useAuthStore } from '@/stores/auth'
import AppIcon from '@/components/AppIcon.vue'

const route = useRoute()
const authStore = useAuthStore()
const isLoggingOut = ref(false)

// 로그인하지 않아도 같은 메뉴를 보여준다. 로그인이 필요한 메뉴는 누르면 그 자리에서 안내한다.
const navItems = [
  { label: '홈', to: '/' },
  { label: '패키지 검색', to: '/packages' },
  { label: '커뮤니티', to: '/community' },
  { label: '.gitignore', to: '/gitignore' },
]
// 내 것인 "내 프로젝트"는 오른쪽의 계정 묶음에 둔다.
const projects = { label: '내 프로젝트', to: '/projects', needsLogin: true }
const loginDialog = ref(null)

// 화면을 옮길 때마다 AI 남은 횟수를 다시 본다.
watch(
  () => [route.path, authStore.token],
  () => (authStore.isAuthenticated ? refreshAiUsage() : (aiUsage.value = null)),
  { immediate: true },
)

// 좁은 화면의 오른쪽 메뉴. dialog가 Esc로 닫기와 포커스 가두기를 맡는다.
const drawer = useTemplateRef('drawer')
const closeDrawer = () => drawer.value?.close()
watch(() => route.fullPath, closeDrawer)

// 남은 횟수 말풍선. popover가 Esc와 바깥 누르기로 닫기를 맡는다.
const bubble = useTemplateRef('bubble')
watch(() => route.fullPath, () => bubble.value?.matches(':popover-open') && bubble.value.hidePopover())

function guide(event, item) {
  if (!item.needsLogin || authStore.isAuthenticated) return
  event.preventDefault()
  closeDrawer()
  loginDialog.value.open()
}

function isCurrent(to) {
  // 분석 결과는 내 프로젝트에 속한다.
  if (to === '/projects' && route.path.startsWith('/analyses/')) return true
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
          <RouterLink :to="projects.to" class="account__item account__projects" :aria-current="isCurrent(projects.to) ? 'page' : undefined" @click.capture="guide($event, projects)">{{ projects.label }}</RouterLink>
          <template v-if="authStore.isAuthenticated">
            <button v-if="aiUsage?.enabled" type="button" class="account__ai" popovertarget="ai-bubble" @click="refreshAiUsage">
              <template v-if="aiKey">AI 내 키<span class="sr-only"> 사용 중</span></template>
              <template v-else>
                <span class="account__ai-long">AI {{ aiUsage.remaining }}회 남음</span>
                <span class="account__ai-short">AI {{ aiUsage.remaining }}<span class="sr-only">회 남음</span></span>
              </template>
            </button>
            <div id="ai-bubble" ref="bubble" popover class="bubble"><AiUsageSummary /></div>
            <RouterLink :to="{ name: 'account' }" class="account__name" :title="`${authStore.user?.username ?? ''} 내 정보`">{{ authStore.user?.username }}</RouterLink>
            <button type="button" class="account__item" :disabled="isLoggingOut" @click="logout">로그아웃</button>
          </template>
          <template v-else>
            <RouterLink to="/login" class="account__item">로그인</RouterLink>
            <RouterLink to="/register" class="account__item account__join">회원가입</RouterLink>
          </template>
        </div>
        <button type="button" class="burger" aria-label="메뉴 열기" aria-haspopup="dialog" @click="drawer.showModal()">
          <AppIcon name="menu" :size="26" />
        </button>
      </div>
    </header>

    <dialog ref="drawer" class="drawer" aria-label="메뉴" @click.self="closeDrawer">
      <div class="drawer__in">
        <button type="button" class="burger drawer__close" aria-label="메뉴 닫기" @click="closeDrawer"><AppIcon name="close" :size="26" /></button>
        <RouterLink v-if="authStore.isAuthenticated" :to="{ name: 'account' }" class="drawer__user" @click="closeDrawer">{{ authStore.user?.username }}<span class="small muted">내 정보</span></RouterLink>
        <nav class="drawer__nav" aria-label="주요 메뉴">
          <RouterLink
            v-for="item in navItems"
            :key="item.to"
            :to="item.to"
            :aria-current="isCurrent(item.to) ? 'page' : undefined"
            @click.capture="guide($event, item)"
            @click="closeDrawer"
          >
            {{ item.label }}
          </RouterLink>
        </nav>
        <AiUsageSummary v-if="authStore.isAuthenticated && aiUsage?.enabled" class="drawer__ai" />
        <nav class="drawer__nav drawer__mine" aria-label="내 메뉴">
          <RouterLink :to="projects.to" :aria-current="isCurrent(projects.to) ? 'page' : undefined" @click.capture="guide($event, projects)" @click="closeDrawer">{{ projects.label }}</RouterLink>
        </nav>
        <div class="drawer__account">
          <button v-if="authStore.isAuthenticated" type="button" class="btn" :disabled="isLoggingOut" @click="logout">로그아웃</button>
          <template v-else>
            <RouterLink to="/login" class="btn" @click="closeDrawer">로그인</RouterLink>
            <RouterLink to="/register" class="btn btn--main" @click="closeDrawer">회원가입</RouterLink>
          </template>
        </div>
      </div>
    </dialog>

    <main class="page" tabindex="-1">
      <slot />
    </main>

    <footer class="footer">
      <div class="footer__in">
        <p class="footer__brand">KKALLAE MALLAE</p>
        <p>Python 패키지, 깔기 전에 확인하세요.</p>
        <nav class="footer__links" aria-label="하단 메뉴">
          <RouterLink to="/#how">사용 방법</RouterLink>
          <RouterLink v-if="authStore.isAuthenticated" to="/ai-usage">AI 사용 한도</RouterLink>
          <ExternalLink href="https://pypi.org">PyPI</ExternalLink>
          <ExternalLink href="https://osv.dev">OSV</ExternalLink>
          <ExternalLink href="https://github.com/github/gitignore">gitignore 템플릿</ExternalLink>
          <ExternalLink href="https://lab.ssafy.com/yeondyu0219/final-pjt">저장소</ExternalLink>
        </nav>
        <p class="footer__copy">© 2026 KKALLAE MALLAE · 하연주 김승현</p>
      </div>
    </footer>
    <LoginDialog ref="loginDialog" text="프로젝트는 로그인하면 만들고 볼 수 있습니다." to="/projects" />
    <AppToast />
  </div>
</template>
