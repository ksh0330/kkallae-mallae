<script setup>
import { RouterLink } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'

// 프로젝트가 어느 단계에 있는지 보여준다. 단계를 누르면 그 일을 하는 곳으로 간다.
defineProps({
  // nextSteps.js의 findStages 결과
  stages: { type: Array, required: true },
})
</script>

<template>
  <nav aria-label="진행 단계">
    <ol class="stages">
      <li v-for="(stage, index) in stages" :key="stage.title">
        <component
          :is="stage.to ? RouterLink : 'div'"
          class="stage"
          :class="{ 'stage--now': stage.isCurrent, 'stage--done': stage.isDone }"
          :to="stage.to ?? undefined"
          :aria-current="stage.isCurrent ? 'step' : undefined"
        >
          <span class="stage__icon"><AppIcon :name="stage.isDone ? 'check' : stage.icon" /></span>
          <span>
            <strong><span class="stage__no">{{ index + 1 }}. </span>{{ stage.title }}</strong>
            <span class="stage__text">{{ stage.text }}</span>
          </span>
        </component>
      </li>
    </ol>
  </nav>
</template>

<style scoped>
.stages { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
/* .page a:not(.btn)의 링크 색과 밑줄보다 우선하도록 .stage를 겹쳐 쓴다. */
.stage.stage.stage {
  display: flex; align-items: center; gap: 12px; height: 100%; padding: 12px 14px;
  border: 2px solid var(--line); border-radius: 12px; color: var(--ink-2); text-decoration: none;
}
a.stage.stage.stage:hover { border-color: var(--brand); }
.stage.stage.stage--now { border-color: var(--brand); background: var(--brand-tint); color: var(--ink); }
.stage.stage.stage--done { color: var(--ink); }
.stage__icon {
  display: grid; flex: none; place-items: center; width: var(--icon-round); height: var(--icon-round);
  border-radius: 50%; background: var(--unknown-bg); color: var(--ink-2);
}
.stage--now .stage__icon { background: var(--brand); color: var(--on-brand); }
.stage--done .stage__icon { background: var(--brand-tint); color: var(--brand); }
.stage strong { display: block; line-height: 1.35; }
.stage__text { display: block; font-size: var(--fs-small); line-height: 1.4; }
.stage--now .stage__text { color: var(--brand); font-weight: 700; }
@media (max-width: 639px) { .stage__icon { display: none; } .stage.stage.stage { padding: 10px 4px; justify-content: center; text-align: center; } .stage__no { display: block; } .stage strong { font-size: var(--fs-small); word-break: keep-all; } }
@media (min-width: 1012px) { .stages { gap: 14px; } }
</style>
