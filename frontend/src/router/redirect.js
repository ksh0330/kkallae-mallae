// 로그인 후 돌아갈 주소. 외부 주소로 보내지 않도록 이 앱의 경로만 허용한다.
export function resolveRedirect(router, value) {
  const fallback = { name: 'project-list' }
  if (typeof value !== 'string' || !/^\/(?![/\\])/.test(value)) return fallback
  const route = router.resolve(value)
  return route.name !== 'not-found' && !route.meta.guestOnly ? route.fullPath : fallback
}
