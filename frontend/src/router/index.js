import { createRouter, createWebHistory } from 'vue-router'
import coreRoutes from './coreRoutes'
import analysisRoutes from './analysisRoutes'

// 도메인별 라우트를 분리해 병렬 개발 시 충돌을 줄인다.
// coreRoutes: 김승현 담당 (대시보드, 인증, 프로젝트, 커뮤니티)
// analysisRoutes: 하연주 담당 (패키지 탐색, 분석 결과, 추천)
const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [...coreRoutes, ...analysisRoutes],
})

export default router
