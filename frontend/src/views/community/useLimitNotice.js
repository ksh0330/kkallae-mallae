import { watch } from 'vue'
import { showToast } from '@/composables/useToast'

// 글자 수는 평소에 보여주지 않고, 서버 한도를 넘는 순간에만 알린다.
export function useLimitNotice(label, value, max) {
  watch(
    () => [...value().trim()].length > max,
    (isOver) => isOver && showToast(`${label}은 ${max}자까지 쓸 수 있습니다.`, { failed: true }),
  )
}
