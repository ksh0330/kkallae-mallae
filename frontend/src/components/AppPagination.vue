<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import { RouterLink } from 'vue-router'
import AppIcon from './AppIcon.vue'

const props = defineProps({
  page: { type: Number, required: true },
  totalPages: { type: Number, required: true },
  label: { type: String, default: '페이지' },
  // 쪽 번호가 주소에 있는 목록은 번호를 받아 이동할 위치를 돌려주는 함수를 넘긴다.
  // 없으면 버튼으로 그리고 update:page만 알린다.
  to: { type: Function, default: null },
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

const items = computed(() => {
  const pages = numbers.value.map((number) => ({ key: number, number, label: `${number}쪽` }))
  if (!hasArrows.value) return pages
  return [
    { key: 'prev', number: first.value - 1, label: `이전 ${groupSize.value}개 페이지`, icon: 'chevron-left' },
    ...pages,
    { key: 'next', number: last.value + 1, label: `다음 ${groupSize.value}개 페이지`, icon: 'chevron-right' },
  ]
})

// 갈 곳이 없는 화살표는 링크 대신 비활성 버튼으로 그린다.
const isDisabled = ({ number }) => number < 1 || number > props.totalPages
const isLink = (item) => Boolean(props.to) && !isDisabled(item)
const attrs = (item) =>
  isLink(item)
    ? { to: props.to(item.number) }
    : { type: 'button', disabled: isDisabled(item), onClick: () => goTo(item.number) }

function goTo(number) {
  if (number !== props.page) emit('update:page', number)
}
</script>

<template>
  <nav v-if="totalPages > 1" class="pagination" :aria-label="label">
    <component
      :is="isLink(item) ? RouterLink : 'button'"
      v-for="item in items"
      :key="item.key"
      v-bind="attrs(item)"
      class="pagination__btn"
      :aria-label="item.label"
      :aria-current="item.number === current ? 'page' : undefined"
    >
      <AppIcon v-if="item.icon" :name="item.icon" />
      <template v-else>{{ item.number }}</template>
    </component>
  </nav>
</template>

<style scoped>
.pagination { display: flex; justify-content: center; gap: 4px; }
/* .page a:not(.btn)의 링크 색과 밑줄보다 우선하도록 .pagination을 함께 쓴다. */
.pagination .pagination__btn.pagination__btn {
  display: inline-flex; align-items: center; justify-content: center;
  flex: 0 1 44px; min-width: 0; min-height: 44px; padding: 0; border: 0; border-radius: var(--radius);
  background: none; color: var(--ink); font: 500 var(--fs-body)/1 var(--font-sans); text-decoration: none;
  font-variant-numeric: tabular-nums; cursor: pointer;
}
.pagination .pagination__btn.pagination__btn:hover:not(:disabled) { background: var(--brand-tint); }
.pagination .pagination__btn.pagination__btn[aria-current='page'] { background: var(--brand); color: var(--on-brand); font-weight: 700; }
.pagination .pagination__btn.pagination__btn:disabled { color: var(--line-strong); opacity: 0.5; cursor: default; }
</style>
