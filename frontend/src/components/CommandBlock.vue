<script setup>
import AppIcon from '@/components/AppIcon.vue'
import { showToast } from '@/composables/useToast'

// 직접 실행할 명령 한 줄. 어두운 터미널 모양이라 파일 내용과 구분된다.
const props = defineProps({
  command: { type: String, required: true },
})

async function copy() {
  try {
    await navigator.clipboard.writeText(props.command)
    showToast('복사했습니다.')
  } catch {
    showToast('복사하지 못했습니다. 직접 선택해서 복사하세요.', { failed: true })
  }
}
</script>

<template>
  <div class="term">
    <code><span class="term__prompt" aria-hidden="true">$ </span>{{ command }}</code>
    <button class="term__copy" type="button" aria-label="명령 복사" title="명령 복사" @click="copy"><AppIcon name="copy" :size="18" /></button>
  </div>
</template>

<style scoped>
.term { display: flex; align-items: center; gap: 8px; padding: 4px 4px 4px 14px; border: 1px solid #30363d; border-radius: var(--radius-card); background: #0d1117; color: #e6edf3; }
.term code { flex: 1; min-width: 0; padding-block: 8px; font-size: var(--fs-small); overflow-wrap: anywhere; }
.term__prompt { color: #9da7b3; user-select: none; }
.term__copy { display: grid; flex: none; place-items: center; width: 40px; height: 40px; border: 0; border-radius: 6px; background: none; color: #9da7b3; cursor: pointer; }
.term__copy:hover { background: #161b22; color: #fff; }
.app .term__copy:focus-visible { outline-color: #fff; }
</style>
