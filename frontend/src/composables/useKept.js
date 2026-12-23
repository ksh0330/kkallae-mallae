import { ref } from 'vue'
import { useAuthStore } from '@/stores/auth'

// 다른 화면에 갔다 돌아와도 남아 있어야 하는 값(AI의 답 등). 새로고침하거나 계정이 바뀌면 사라진다.
const store = new Map()

export function useKept(key, initial) {
  const id = `${useAuthStore().token}:${key}`
  if (!store.has(id)) store.set(id, ref(initial))
  return store.get(id)
}
