<script setup>
import { computed, ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import { MAX_STEPS, sortSteps } from './nextSteps'

// 가장 급한 일 하나를 크게, 남은 일은 급한 순서의 짧은 줄로 보여준다. 넘치는 것은 접는다.
// 할 일이 없으면 아무것도 그리지 않는다. 할 일이 없다는 것이 안전하다는 뜻은 아니기 때문이다.
const props = defineProps({
  steps: { type: Array, required: true },
  // 여러 프로젝트의 할 일을 모아 보여줄 때 프로젝트 이름을 적는다.
  showProject: { type: Boolean, default: false },
  // 분석을 바로 실행할 수 있는 화면에서는 이동하지 않고 analyse를 알린다.
  canAnalyse: { type: Boolean, default: false },
})
const emit = defineEmits(['analyse'])
const sorted = computed(() => sortSteps(props.steps))
const first = computed(() => sorted.value[0])
const rest = computed(() => sorted.value.slice(1))
const groups = computed(() => [rest.value.slice(0, MAX_STEPS - 1), rest.value.slice(MAX_STEPS - 1)])
const isOpen = ref(false)
</script>

<template>
  <section v-if="first" class="todo" aria-labelledby="next-steps-title">
    <h2 id="next-steps-title" class="todo__label">지금 할 일</h2>
    <div class="todo__main" :class="{ 'todo__main--alert': ['conflict', 'vulnerable'].includes(first.kind) }">
      <span class="todo__icon"><AppIcon :name="first.icon" :size="34" /></span>
      <div class="todo__body">
        <p v-if="showProject && first.projectName" class="small muted">{{ first.projectName }}</p>
        <p class="todo__title"><span v-if="first.isOptional" class="tag">권장</span> {{ first.title }}</p>
        <p class="muted"><SentenceLines :text="first.text" /></p>
      </div>
      <button v-if="canAnalyse && first.kind === 'analyse'" class="btn btn--main btn--cta" type="button" @click="emit('analyse')">
        {{ first.button }}
      </button>
      <RouterLink v-else class="btn btn--main btn--cta" :to="first.to">{{ first.button }}</RouterLink>
    </div>
    <template v-if="rest.length">
      <p class="todo__count">남은 일 {{ rest.length }}</p>
      <ul class="todo__more">
        <li v-for="step in groups[0]" :key="step.key">
          <RouterLink class="more-link" :to="step.to">
            <AppIcon :name="step.icon" :size="20" />
            <span><span v-if="step.isOptional" class="tag">권장</span> <template v-if="showProject">{{ step.projectName }}: </template>{{ step.title }}</span>
            <AppIcon name="chevron-right" :size="18" />
          </RouterLink>
        </li>
      </ul>
      <details v-if="groups[1].length" class="more">
        <summary @click="isOpen = !isOpen">{{ isOpen ? '접기' : `${groups[1].length}개 더 보기` }}</summary>
        <ul class="todo__more">
          <li v-for="step in groups[1]" :key="step.key">
            <RouterLink class="more-link" :to="step.to">
              <AppIcon :name="step.icon" :size="20" />
              <span><span v-if="step.isOptional" class="tag">권장</span> <template v-if="showProject">{{ step.projectName }}: </template>{{ step.title }}</span>
              <AppIcon name="chevron-right" :size="18" />
            </RouterLink>
          </li>
        </ul>
      </details>
    </template>
  </section>
</template>

<style scoped>
.todo { display: grid; gap: 12px; margin-block: 8px 20px; }
.todo__label { color: var(--brand); font-size: var(--fs-body); font-weight: 700; }
.todo__main {
  display: grid; gap: 16px; padding: clamp(20px, 2.4vw, 36px);
  border: 2px solid var(--brand); border-radius: var(--radius-card); background: var(--brand-tint);
}
.todo__icon {
  display: grid; place-items: center; width: 64px; height: 64px;
  border-radius: 50%; background: var(--ground); color: var(--brand);
}
.todo__main--alert .todo__icon { background: var(--block-bg); color: var(--block); }
.todo__body { display: grid; gap: 4px; min-width: 0; overflow-wrap: anywhere; }
.todo__title { font-size: clamp(22px, 2.1vw, 36px); line-height: 1.3; font-weight: 800; letter-spacing: -0.03em; }
.todo__count { color: var(--ink-2); font-size: var(--fs-small); font-weight: 700; }
.todo__more { display: grid; justify-items: start; }
/* .page a:not(.btn)의 링크 색과 밑줄보다 우선하도록 겹쳐 쓴다. */
.more-link.more-link.more-link { display: inline-flex; align-items: center; gap: 8px; min-height: 44px; color: var(--ink); text-decoration: none; }
.more-link.more-link.more-link:hover { color: var(--brand); text-decoration: underline; }
.more-link .app-icon { flex: none; color: var(--ink-2); }
@media (min-width: 768px) {
  .todo__main { grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 24px; }
}
</style>
