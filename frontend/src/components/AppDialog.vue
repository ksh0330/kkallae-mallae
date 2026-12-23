<script setup>
import { nextTick, onBeforeUnmount, ref } from 'vue'
import { useRouter } from 'vue-router'
import AppIcon from './AppIcon.vue'

// 화면을 옮기지 않고 안내하거나 확인받는 창. 브라우저의 dialog가 Esc로 닫기와 포커스 가두기, 닫은 뒤 원래 버튼으로 돌아가기를 맡는다.
defineProps({
  title: { type: String, required: true },
})
const emit = defineEmits(['close'])

const dialog = ref(null)
defineExpose({
  open: () => dialog.value.showModal(),
  close: () => dialog.value.close(),
})

// 상단 메뉴처럼 화면이 바뀌어도 남는 곳에서 연 창도 이동하면 닫는다.
// 주소가 같아도 실행되므로 이미 로그인 화면에 있을 때 로그인을 눌러도 닫힌다.
const stopWatching = useRouter().afterEach(async (to, from) => {
  if (!dialog.value?.open) return
  dialog.value.close()
  if (to.path === from.path) return
  // 창을 열었던 버튼이 아니라 새 화면에서 이어서 쓰게 한다.
  await nextTick()
  document.querySelector('main')?.focus({ preventScroll: true })
})
onBeforeUnmount(stopWatching)
</script>

<template>
  <!-- 바깥의 어두운 곳을 눌러도 닫힌다. 안쪽을 누르면 target이 dialog가 아니다. -->
  <dialog ref="dialog" class="dialog" :aria-label="title" @close="emit('close')" @click.self="dialog.close()">
    <div class="dialog__in">
      <div class="dialog__head">
        <h2 class="h2">{{ title }}</h2>
        <button class="btn btn--icon" type="button" aria-label="닫기" @click="dialog.close()"><AppIcon name="close" /></button>
      </div>
      <slot />
    </div>
  </dialog>
</template>

<style scoped>
.dialog {
  width: min(560px, 100vw - 32px); max-height: calc(100svh - 32px); padding: 0; overflow: auto;
  border: 0; border-radius: 14px; background: var(--ground); color: var(--ink);
}
.dialog::backdrop { background: rgb(23 33 43 / 0.55); }
.dialog__in { display: grid; gap: 20px; padding: clamp(20px, 3vw, 32px); }
.dialog__head { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.dialog__head .btn { border-color: transparent; }
</style>
