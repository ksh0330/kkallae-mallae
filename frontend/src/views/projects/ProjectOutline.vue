<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'

// 프로젝트 화면의 목차. 구역마다 끝났는지, 남은 것이 있는지 보여주고 누르면 그 구역으로 이동한다.
const props = defineProps({
  // { id, title, short, done, note, isCurrent }. id는 화면 구역의 id.
  items: { type: Array, required: true },
})
const emit = defineEmits(['go'])

const active = ref('')
// 누른 항목은 이동이 끝날 때까지 그대로 강조한다. 화면 아래쪽 구역은 맨 위까지 올라오지 못한다.
let holdUntil = 0

function follow() {
  if (Date.now() < holdUntil) return
  let found = props.items[0]?.id ?? ''
  for (const { id } of props.items) {
    const section = document.getElementById(id)
    if (section && section.getBoundingClientRect().top < window.innerHeight * 0.35) found = id
  }
  if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4) found = props.items.at(-1)?.id
  active.value = found
}

async function go(id) {
  active.value = id
  holdUntil = Date.now() + 800
  emit('go', id)
  await nextTick()
  const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  document.getElementById(id)?.scrollIntoView({ behavior: calm ? 'auto' : 'smooth' })
}

onMounted(() => {
  window.addEventListener('scroll', follow, { passive: true })
  follow()
})
onBeforeUnmount(() => window.removeEventListener('scroll', follow))
</script>

<template>
  <nav class="outline" aria-label="프로젝트 진행도">
    <ol>
      <li v-for="item in items" :key="item.id">
        <button
          type="button"
          class="step"
          :class="{ 'step--active': item.id === active, 'step--done': item.done, 'step--now': item.isCurrent }"
          :aria-current="item.id === active ? 'location' : undefined"
          @click="go(item.id)"
        >
          <span class="step__mark" aria-hidden="true"><AppIcon v-if="item.done" name="check" :size="14" /></span>
          <span class="step__title"><span class="full">{{ item.title }}</span><span class="short" aria-hidden="true">{{ item.short }}</span></span>
          <span v-if="item.done" class="sr-only">완료</span>
          <span v-if="item.note" class="step__note">{{ item.note }}</span>
        </button>
      </li>
    </ol>
  </nav>
</template>

<style scoped>
ol {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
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
  width: 20px;
  height: 20px;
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

@media (min-width: 1012px) {
  ol {
    grid-template-columns: minmax(0, 1fr);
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
    background: var(--brand-tint);
  }

  .step__note {
    margin-left: auto;
  }

  .full {
    display: inline;
  }

  .short {
    display: none;
  }
}
</style>
