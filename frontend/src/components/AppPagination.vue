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

// 휴대폰에서는 누르는 칸이 좁아지지 않게 번호를 3개만 보여준다.
const narrowQuery = window.matchMedia('(max-width: 767px)')
const isNarrow = ref(narrowQuery.matches)
function onWidthChange(event) {
  isNarrow.value = event.matches
}
narrowQuery.addEventListener('change', onWidthChange)
onBeforeUnmount(() => narrowQuery.removeEventListener('change', onWidthChange))

const current = computed(() => Math.min(Math.max(props.page, 1), props.totalPages))
// 지금 쪽이 가운데 오게 한다.
const numbers = computed(() => {
  const size = Math.min(isNarrow.value ? 3 : 9, props.totalPages)
  const first = Math.min(Math.max(current.value - Math.floor(size / 2), 1), props.totalPages - size + 1)
  return Array.from({ length: size }, (_, index) => first + index)
})

const items = computed(() => [
  { key: 'first', number: 1, label: '첫 쪽', icon: 'chevrons-left' },
  { key: 'prev', number: current.value - 1, label: '이전 쪽', icon: 'chevron-left' },
  ...numbers.value.map((number) => ({ key: number, number, label: `${number}쪽` })),
  { key: 'next', number: current.value + 1, label: '다음 쪽', icon: 'chevron-right' },
  { key: 'last', number: props.totalPages, label: '마지막 쪽', icon: 'chevrons-right' },
])

// 갈 곳이 없는 화살표는 링크 대신 비활성 버튼으로 그린다.
const isDisabled = ({ number, icon }) => number < 1 || number > props.totalPages || Boolean(icon && number === current.value)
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
      :title="item.icon ? item.label : undefined"
      :aria-current="item.key === current ? 'page' : undefined"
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
