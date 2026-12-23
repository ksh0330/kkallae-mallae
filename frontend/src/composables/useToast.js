import { ref } from 'vue'

const SHOWN_MS = 3500

// 저장, 복사, 승인처럼 짧게 끝난 일을 한 곳에서 알린다. AppToast.vue가 화면 아래에 그린다.
export const toast = ref(null)
let timer

export function showToast(text, { failed = false } = {}) {
  clearTimeout(timer)
  toast.value = { text, failed }
  timer = setTimeout(() => (toast.value = null), SHOWN_MS)
}
