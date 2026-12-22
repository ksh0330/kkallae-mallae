<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import AppIcon from './AppIcon.vue'

const props = defineProps({
  page: { type: Number, required: true },
  totalPages: { type: Number, required: true },
  label: { type: String, default: '페이지' },
})
const emit = defineEmits(['update:page'])

// 좁은 화면에서는 번호를 5개씩, 그 외에는 10개씩 보여준다.
const narrowQuery = window.matchMedia('(max-width: 767px)')
const isNarrow = ref(narrowQuery.matches)
function onWidthChange(event) {
  isNarrow.value = event.matches
}
narrowQuery.addEventListener('change', onWidthChange)
onBeforeUnmount(() => narrowQuery.removeEventListener('change', onWidthChange))

const groupSize = computed(() => (isNarrow.value ? 5 : 10))
const current = computed(() => Math.min(Math.max(props.page, 1), props.totalPages))
const first = computed(() => Math.floor((current.value - 1) / groupSize.value) * groupSize.value + 1)
const last = computed(() => Math.min(first.value + groupSize.value - 1, props.totalPages))
const numbers = computed(() =>
  Array.from({ length: last.value - first.value + 1 }, (_, index) => first.value + index),
)
const hasArrows = computed(() => props.totalPages > groupSize.value)

function goTo(number) {
  if (number !== props.page) emit('update:page', number)
}
</script>

<template>
  <nav v-if="totalPages > 1" class="pagination" :aria-label="label">
    <button
      v-if="hasArrows"
      type="button"
      class="pagination__btn"
      :aria-label="`이전 ${groupSize}개 페이지`"
      :disabled="first === 1"
      @click="goTo(first - 1)"
    >
      <AppIcon name="chevron-left" />
    </button>
    <button
      v-for="number in numbers"
      :key="number"
      type="button"
      class="pagination__btn"
      :aria-current="number === current ? 'page' : undefined"
      @click="goTo(number)"
    >
      {{ number }}
    </button>
    <button
      v-if="hasArrows"
      type="button"
      class="pagination__btn"
      :aria-label="`다음 ${groupSize}개 페이지`"
      :disabled="last === totalPages"
      @click="goTo(last + 1)"
    >
      <AppIcon name="chevron-right" />
    </button>
  </nav>
</template>

<style scoped>
.pagination { display: flex; justify-content: center; gap: 4px; }
.pagination__btn {
  display: inline-flex; align-items: center; justify-content: center;
  min-width: 44px; min-height: 44px; padding: 0; border: 0; border-radius: var(--radius);
  background: none; color: var(--ink); font: 500 16px/1 var(--font-sans);
  font-variant-numeric: tabular-nums; cursor: pointer;
}
.pagination__btn:hover:not(:disabled) { background: var(--brand-tint); }
.pagination__btn[aria-current='page'],
.pagination__btn[aria-current='page']:hover { background: var(--brand); color: var(--on-brand); font-weight: 700; }
.pagination__btn:disabled { color: var(--line-strong); opacity: 0.5; cursor: default; }

@media (max-width: 767px) {
  .pagination__btn { flex: 1 1 0; min-width: 0; max-width: 48px; height: 44px; }
}
</style>
