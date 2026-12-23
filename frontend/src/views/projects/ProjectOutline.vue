<script setup>
import AppIcon from '@/components/AppIcon.vue'

// 프로젝트의 진행 단계. 누르면 그 단계의 화면을 연다. 끝난 단계, 지금 할 일, 보고 있는 단계를 다르게 보여 준다.
defineProps({
  // { id, title, short, done, note, remaining, isCurrent }
  items: { type: Array, required: true },
  selected: { type: String, required: true },
})
const emit = defineEmits(['go'])
</script>

<template>
  <nav class="outline" aria-label="프로젝트 진행도">
    <ol>
      <li v-for="(item, index) in items" :key="item.id">
        <button
          type="button"
          class="step"
          :class="{ 'step--extra': item.extra, 'step--active': item.id === selected, 'step--done': item.done, 'step--now': item.isCurrent, 'step--remaining': item.remaining }"
          :aria-current="item.id === selected ? 'step' : undefined"
          @click="emit('go', item.id)"
        >
          <span class="step__mark" aria-hidden="true"><AppIcon v-if="item.done" name="check" :size="14" /><AppIcon v-else-if="item.extra" name="download" :size="14" /><template v-else>{{ index + 1 }}</template></span>
          <span class="step__title"><span class="full">{{ item.title }}</span><span class="short" aria-hidden="true">{{ item.short }}</span></span>
          <span v-if="item.done" class="sr-only">완료</span>
          <span v-if="item.note" class="step__note">{{ item.note }}</span>
          <span v-if="item.remaining" class="step__remaining">{{ item.remaining }}</span>
        </button>
      </li>
    </ol>
  </nav>
</template>

<style scoped>
ol {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(0, 1fr);
  margin: 0;
  padding: 0;
  list-style: none;
}

.step {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  width: 100%;
  height: 100%;
  min-height: 44px;
  padding: 6px 0;
  border: 0;
  border-bottom: 3px solid var(--line);
  background: none;
  color: var(--ink-2);
  font: inherit;
  font-size: var(--fs-small);
  white-space: nowrap;
  cursor: pointer;
}

.step--active {
  border-bottom-color: var(--brand);
  color: var(--brand);
  font-weight: 700;
}

.step__mark {
  display: grid;
  flex: none;
  place-items: center;
  width: 22px;
  height: 22px;
  font-size: 12px;
  font-weight: 700;
  border: 2px solid var(--line-strong);
  border-radius: 50%;
}

.step--done .step__mark {
  border-color: var(--brand);
  background: var(--brand);
  color: var(--on-brand);
}

.step--now .step__mark {
  border-color: var(--brand);
  box-shadow: 0 0 0 3px var(--brand-tint);
}

.step__note {
  color: var(--brand);
  font-size: 12px;
  font-weight: 700;
}

.full {
  display: none;
}

.step__remaining {
  font-size: 12px;
  white-space: normal;
}

.step--extra .step__mark {
  border-color: transparent;
}

@media (min-width: 1012px) {
  ol {
    grid-auto-flow: row;
    grid-auto-columns: auto;
    gap: 2px;
  }

  .step {
    flex-direction: row;
    gap: 10px;
    padding: 8px 10px;
    border-bottom: 0;
    border-left: 3px solid var(--line);
    font-size: var(--fs-body);
    text-align: left;
  }

  .step--active {
    border-left-color: var(--brand);
    border-radius: 8px;
    background: var(--brand);
    color: var(--on-brand);
  }

  .step--active .step__note {
    color: var(--on-brand);
  }

  /* 고른 단계의 동그라미는 테두리 하나만 둔다. */
  .step--active .step__mark {
    border-color: var(--on-brand);
    box-shadow: none;
  }

  .step__note {
    margin-left: auto;
  }

  .step--remaining {
    flex-wrap: wrap;
  }

  .step__remaining {
    flex-basis: 100%;
    padding-left: 32px;
  }

  .step--extra {
    margin-top: 12px;
  }

  .full {
    display: inline;
  }

  .short {
    display: none;
  }
}
</style>
