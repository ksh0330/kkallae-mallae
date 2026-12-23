<script setup>
import { computed } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import { MAX_STEPS, sortSteps } from './nextSteps'

// 할 일이 없으면 아무것도 그리지 않는다. 할 일이 없다는 것이 안전하다는 뜻은 아니기 때문이다.
const props = defineProps({
  steps: { type: Array, required: true },
  // 여러 프로젝트의 할 일을 모아 보여줄 때 프로젝트 이름을 적는다.
  showProject: { type: Boolean, default: false },
})
const shown = computed(() => sortSteps(props.steps).slice(0, MAX_STEPS))
</script>

<template>
  <section v-if="shown.length" class="section stack" aria-labelledby="next-steps-title">
    <h2 id="next-steps-title" class="h2">다음에 할 일</h2>
    <ol class="steps">
      <li v-for="step in shown" :key="step.key">
        <RouterLink class="step" :class="{ 'step--alert': step.kind === 'vulnerable' }" :to="step.to">
          <span class="step__icon"><AppIcon :name="step.icon" /></span>
          <span class="step__body">
            <span v-if="showProject" class="small muted">{{ step.projectName }}</span>
            <strong>{{ step.title }}</strong>
            <span class="small muted">{{ step.text }}</span>
          </span>
          <AppIcon class="step__go" name="chevron-right" />
        </RouterLink>
      </li>
    </ol>
  </section>
</template>

<style scoped>
.steps { display: grid; gap: 10px; }
/* .page a:not(.btn)의 링크 색과 밑줄보다 우선하도록 .step을 겹쳐 쓴다. */
.step.step.step {
  display: flex; align-items: center; gap: 14px; min-height: 72px; padding: 14px 16px;
  border: 1px solid var(--line); border-radius: 12px; background: var(--ground); color: var(--ink); text-decoration: none;
}
.step.step.step:hover { border-color: var(--brand); background: var(--brand-tint); }
.step__icon {
  display: grid; flex: none; place-items: center; width: var(--icon-round); height: var(--icon-round);
  border-radius: 50%; background: var(--brand-tint); color: var(--brand);
}
.step--alert .step__icon { background: var(--block-bg); color: var(--block); }
.step__body { flex: 1; min-width: 0; display: grid; gap: 2px; overflow-wrap: anywhere; }
.step__body strong { font-size: max(var(--fs-body), var(--fs-lead) - 2px); }
.step__go { color: var(--ink-2); }
@media (prefers-reduced-motion: no-preference) {
  .step { transition: background-color .15s, border-color .15s; }
  .step__go { transition: transform .15s; }
  .step:hover .step__go { transform: translateX(3px); }
}
</style>
