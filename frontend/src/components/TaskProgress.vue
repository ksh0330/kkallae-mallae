<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import AppIcon from './AppIcon.vue'

// 오래 걸리는 일을 기다리는 동안과 실패했을 때 보여준다.
// 서버가 진행률을 알려 주지 않으므로 퍼센트나 끝난 단계를 표시하지 않고, 지난 시간과 하는 일만 적는다.
const props = defineProps({
  pending: { type: Boolean, required: true },
  title: { type: String, required: true },
  // 이 작업이 하는 일
  steps: { type: Array, default: () => [] },
  error: { type: String, default: '' },
  // 입력을 고쳐야 하는 오류처럼 다시 눌러도 같은 결과이면 끈다.
  retryable: { type: Boolean, default: true },
})
const emit = defineEmits(['retry'])

const seconds = ref(0)
let timer
watch(
  () => props.pending,
  (pending) => {
    clearInterval(timer)
    if (!pending) return
    const startedAt = Date.now()
    seconds.value = 0
    timer = setInterval(() => (seconds.value = Math.floor((Date.now() - startedAt) / 1000)), 1000)
  },
  { immediate: true },
)
onBeforeUnmount(() => clearInterval(timer))
</script>

<template>
  <div v-if="pending" class="task">
    <p class="task__head">
      <strong role="status">{{ title }}</strong>
      <span class="muted" aria-hidden="true">{{ seconds }}초 지남</span>
    </p>
    <div class="task__bar" aria-hidden="true"><span /></div>
    <ol v-if="steps.length" class="task__steps small" aria-label="이 작업이 하는 일">
      <li v-for="step in steps" :key="step">{{ step }}</li>
    </ol>
    <slot />
  </div>
  <div v-else-if="error" class="task task--error" role="alert">
    <p>{{ error }}</p>
    <button v-if="retryable" class="btn" type="button" @click="emit('retry')"><AppIcon name="refresh" />다시 시도</button>
  </div>
</template>

<style scoped>
.task { display: grid; gap: 10px; padding: 20px; border-radius: var(--radius-card); background: var(--brand-tint); }
.task__head { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 4px 16px; font-variant-numeric: tabular-nums; }
.task__bar { height: 8px; overflow: hidden; border-radius: 4px; background: #d6dcf3; }
.task__bar span { display: block; width: 30%; height: 100%; border-radius: 4px; background: var(--brand); animation: slide 1.8s ease-in-out infinite; }
.task__steps { display: grid; gap: 6px; margin: 0; padding: 0; list-style: none; }
.task__steps li { position: relative; min-width: 0; padding-left: 20px; color: var(--ink-2); }
.task__steps li::before { content: ''; position: absolute; left: 3px; top: 0.6em; width: 7px; height: 7px; border-radius: 50%; background: var(--brand); }
.task__steps li:not(:last-child)::after { content: ''; position: absolute; left: 6px; top: calc(0.6em + 9px); bottom: -0.6em; width: 1px; background: var(--brand); opacity: 0.35; }
.task--error { justify-items: start; background: var(--block-bg); color: var(--block); }
@keyframes slide { from { transform: translateX(-100%); } to { transform: translateX(334%); } }
@media (prefers-reduced-motion: reduce) { .task__bar { display: none; } }
</style>
