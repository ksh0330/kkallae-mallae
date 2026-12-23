import { onBeforeUnmount, onMounted } from 'vue'
import { onBeforeRouteLeave, onBeforeRouteUpdate } from 'vue-router'

// 저장하지 않은 내용이 있을 때 화면을 옮기면 dialog(AppDialog)로 묻는다.
// 새로고침과 탭 닫기는 브라우저가 정한 창만 띄울 수 있다.
export function useLeaveConfirm(dialog, isDirty) {
  let answer = null

  function reply(isLeaving) {
    answer?.(isLeaving)
    answer = null
  }

  function confirm() {
    reply(false)
    if (!isDirty() || !dialog.value) return true
    dialog.value.open()
    return new Promise((resolve) => (answer = resolve))
  }
  // 주소의 #이나 검색 조건만 바뀌면 쓰던 내용이 그대로 남는다.
  onBeforeRouteUpdate((to, from) => (to.path === from.path ? true : confirm()))
  onBeforeRouteLeave(confirm)

  function onBeforeUnload(event) {
    if (isDirty()) event.preventDefault()
  }
  onMounted(() => window.addEventListener('beforeunload', onBeforeUnload))
  onBeforeUnmount(() => window.removeEventListener('beforeunload', onBeforeUnload))

  // 창을 닫는 것(Esc, X, 바깥 누르기)은 계속 쓰기와 같다.
  return { leave: () => reply(true), stay: () => reply(false) }
}
