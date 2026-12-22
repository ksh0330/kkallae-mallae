# frontend

Vue 3 SPA (Vite + Vue Router + Pinia + Axios) 기반 프론트엔드 프로젝트입니다.

## 구조 및 담당

- 공통 기반: `src/layouts/AppLayout.vue`, `src/components/`, `src/composables/`, `src/assets/`, `src/api/client.js`, `src/stores/auth.js`, `src/router/index.js`
- 김승현 담당: `src/router/coreRoutes.js`, `src/views/DashboardView.vue`, `src/views/home/`, `src/views/AiUsageView.vue`, `src/views/auth/`, `src/views/projects/`, `src/views/community/`
- 하연주 담당: `src/router/analysisRoutes.js`, `src/views/packages/`, `src/views/analysis/`

서비스 이름은 `src/brand.js`에서만 바꿉니다.

병렬 작업 시 라우트 충돌을 줄이기 위해 `coreRoutes.js`와 `analysisRoutes.js`로 분리되어 있습니다.

## 로컬 실행 방법

```bash
cd frontend
cp .env.example .env
npm install
npm run dev       # http://localhost:5173
npm run build     # 프로덕션 빌드 검증
npm run build:deploy  # 배포용. VITE_API_BASE_URL이 없으면 멈춤
```

- `VITE_` 변수는 빌드 결과에 포함되어 브라우저에 노출되므로 API Key 등 비밀값을 절대 넣지 않습니다.
