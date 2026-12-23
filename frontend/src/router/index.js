import { watch } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { BRAND_NAME } from '@/brand'
import coreRoutes from './coreRoutes'
import analysisRoutes from './analysisRoutes'
import NotFoundView from '@/views/NotFoundView.vue'

// 도메인별 라우트를 분리해 병렬 개발 시 충돌을 줄인다.
// coreRoutes: 김승현 담당 (대시보드, 인증, 프로젝트, 커뮤니티)
// analysisRoutes: 하연주 담당 (패키지 탐색, 분석 결과, 추천)
const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    ...coreRoutes,
    ...analysisRoutes,
    { path: '/:pathMatch(.*)*', name: 'not-found', component: NotFoundView, meta: { title: '없는 페이지' } },
  ],
  // 다른 화면이나 다른 쪽으로 가면 맨 위부터, 뒤로 가면 보던 위치부터, #이름이 있으면 그 구역부터 보여준다.
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) return savedPosition
    const target = to.hash && document.getElementById(to.hash.slice(1))
    if (target) {
      target.scrollIntoView()
      return false
    }
    return to.path !== from.path || to.query.page !== from.query.page ? { top: 0 } : undefined
  },
})

let isWatchingAuth = false

// 로그아웃하면 어느 화면에서든, 토큰이 만료되면 보호 화면에서만 로그인 화면으로 보낸다.
function watchAuth(authStore) {
  if (isWatchingAuth) return
  isWatchingAuth = true
  watch(
    () => authStore.isAuthenticated,
    (isAuthenticated) => {
      if (isAuthenticated) return
      const current = router.currentRoute.value
      if (!authStore.isExpired) {
        router.push({ name: 'login' })
      } else if (current.meta.requiresAuth) {
        router.push({ name: 'login', query: { redirect: current.fullPath } })
      }
    },
  )
}

// meta.requiresAuth: 로그인 필요, meta.guestOnly: 로그인하지 않은 사용자만
router.beforeEach(async (to) => {
  const authStore = useAuthStore()
  watchAuth(authStore)
  await authStore.restore()
  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.meta.guestOnly && authStore.isAuthenticated) {
    return { name: 'project-list' }
  }
  return true
})

// 브라우저 탭과 검색 결과에 보이는 제목. 패키지 화면은 패키지 이름을 넣는다.
const homeTitle = document.title
router.afterEach((to, from, failure) => {
  if (failure) return
  const title = to.name === 'package-detail' ? to.params.name : to.meta.title
  document.title = title ? `${title} | ${BRAND_NAME}` : homeTitle
})

export default router
