import { ref } from 'vue'

const SHOWN_MS = 1800

// 저장, 복사, 승인처럼 짧게 끝난 일을 한 곳에서 알린다. AppToast.vue가 화면 위에 그린다. 실패는 읽을 시간이 더 필요해 오래 둔다.
export const toast = ref(null)
let timer

export function showToast(text, { failed = false } = {}) {
  clearTimeout(timer)
  toast.value = { text, failed }
  timer = setTimeout(() => (toast.value = null), failed ? SHOWN_MS * 2 : SHOWN_MS)
}
