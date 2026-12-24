// own-key.test.mjs가 탭 하나를 흉내 낼 때 읽는 모듈. 한 번에 읽어야 모두 같은 상태를 함께 쓴다.
export * as keys from '@/api/aiKey'
export * as ai from '@/api/ai'
export * as store from '@/api/session'
export { default as client } from '@/api/client'
export * as wake from '@/api/wake'
export { useAuthStore } from '@/stores/auth'
