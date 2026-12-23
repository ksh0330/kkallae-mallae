<script setup>
import { nextTick, onBeforeUnmount, ref } from 'vue'
import { useRouter } from 'vue-router'
import AppIcon from './AppIcon.vue'

// 화면을 옮기지 않고 안내하거나 확인받는 창. 브라우저의 dialog가 Esc로 닫기와 포커스 가두기, 닫은 뒤 원래 버튼으로 돌아가기를 맡는다.
defineProps({
  title: { type: String, required: true },
  // 'info' | 'success' | 'error' | 'warning'이면 아이콘을 가운데 둔 짧은 알림 창. 비우면 내용·입력용 창
  kind: { type: String, default: '' },
})
const ICONS = { info: 'info', success: 'check', error: 'close', warning: 'alert' }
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
  <dialog ref="dialog" class="dialog" :class="kind ? ['dialog--notice', `dialog--${kind}`] : 'dialog--form'" :aria-label="title" @close="emit('close')" @click.self="dialog.close()">
    <div class="dialog__in">
      <button v-if="kind" class="btn btn--icon btn--text dialog__x" type="button" aria-label="닫기" @click="dialog.close()"><AppIcon name="close" /></button>
      <span v-if="kind" class="dialog__icon"><AppIcon :name="ICONS[kind]" :size="30" /></span>
      <div class="dialog__head">
        <h2 class="dialog__title">{{ title }}</h2>
        <button v-if="!kind" class="btn btn--icon btn--text" type="button" aria-label="닫기" @click="dialog.close()"><AppIcon name="close" /></button>
      </div>
      <div class="dialog__body"><slot /></div>
    </div>
  </dialog>
</template>

<style scoped>
.dialog {
  width: min(560px, 100vw - 32px); max-height: calc(100svh - 32px); padding: 0; overflow: auto;
  border: 0; border-radius: 10px; background: var(--ground); color: var(--ink);
}
.dialog::backdrop { background: rgb(23 33 43 / 0.45); }
.dialog__title { margin: 0; line-height: 1.4; font-weight: 700; }
.dialog__body { display: grid; gap: 16px; }

/* 창이 낮아 내용이 넘쳐도 제목과 버튼은 보인다. */
.dialog--form .dialog__head { position: sticky; top: 0; z-index: 1; display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 10px 16px; border-bottom: 1px solid var(--line); background: #f6f8fa; }
.dialog--form .dialog__title { font-size: var(--fs-body); }
.dialog--form .dialog__body { padding: 16px; }
.dialog--form .dialog__body > :deep(.actions:last-child) { position: sticky; bottom: 0; background: var(--ground); justify-content: flex-end; margin: 0 -16px -16px; padding: 12px 16px; border-top: 1px solid var(--line); }
.dialog--form .dialog__body > :deep(.actions:last-child > .btn) { flex: none; }

.dialog--notice { width: min(420px, 100vw - 32px); border-radius: 18px; text-align: center; }
.dialog__x { position: absolute; top: 10px; right: 10px; }
.dialog--notice .dialog__in { position: relative; display: grid; justify-items: center; gap: 12px; padding: 28px; }
.dialog--notice .dialog__title { font-size: 22px; }
.dialog--notice .dialog__body { justify-self: stretch; }
.dialog--notice .dialog__body > :deep(.actions) { flex-wrap: nowrap; }
.dialog--notice .dialog__body > :deep(.actions > .btn) { flex: 1 1 0; min-width: 0; }
.dialog__icon { display: grid; place-items: center; width: 60px; height: 60px; border-radius: 50%; background: var(--brand-tint); color: var(--brand); }
.dialog--error .dialog__icon { background: var(--block-bg); color: var(--block); }
.dialog--warning .dialog__icon { background: var(--review-bg); color: var(--review); }
</style>
