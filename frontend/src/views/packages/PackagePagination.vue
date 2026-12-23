<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import { RouterLink } from 'vue-router'

// ‹ ›는 한 쪽씩, « »는 10쪽씩 옮긴다. 넘어가면 첫 쪽이나 마지막 쪽에서 멈춘다.
const JUMP = 10

const props = defineProps({
  page: { type: Number, required: true },
  totalPages: { type: Number, required: true },
  // 쪽 번호를 받아 이동할 위치를 돌려주는 함수
  to: { type: Function, required: true },
})

// 휴대폰에서는 누르는 칸이 40px보다 좁아지지 않게 번호를 3개만 보여준다.
const narrowQuery = window.matchMedia('(max-width: 767px)')
const isNarrow = ref(narrowQuery.matches)
const onWidthChange = (event) => (isNarrow.value = event.matches)
narrowQuery.addEventListener('change', onWidthChange)
onBeforeUnmount(() => narrowQuery.removeEventListener('change', onWidthChange))

const current = computed(() => Math.min(Math.max(props.page, 1), props.totalPages))
// 지금 쪽이 가운데 오게 한다.
const numbers = computed(() => {
  const size = Math.min(isNarrow.value ? 3 : 9, props.totalPages)
  const first = Math.min(Math.max(current.value - Math.floor(size / 2), 1), props.totalPages - size + 1)
  return Array.from({ length: size }, (_, index) => first + index)
})

const arrow = (text, label, step) => {
  const number = Math.min(Math.max(current.value + step, 1), props.totalPages)
  return { key: text, text, label, number, isDisabled: number === current.value }
}
const items = computed(() => {
  const hasJump = props.totalPages > JUMP
  return [
    ...(hasJump ? [arrow('«', `이전 ${JUMP}쪽`, -JUMP)] : []),
    arrow('‹', '이전 쪽', -1),
    ...numbers.value.map((number) => ({ key: number, text: number, label: `${number}쪽`, number })),
    arrow('›', '다음 쪽', 1),
    ...(hasJump ? [arrow('»', `다음 ${JUMP}쪽`, JUMP)] : []),
  ]
})
</script>

<template>
  <nav v-if="totalPages > 1" class="pages" aria-label="패키지 목록 페이지">
    <component
      :is="item.isDisabled ? 'button' : RouterLink"
      v-for="item in items"
      :key="item.key"
      v-bind="item.isDisabled ? { type: 'button', disabled: true } : { to: to(item.number) }"
      class="pages__item"
      :class="{ 'pages__item--arrow': typeof item.key === 'string' }"
      :aria-label="item.label"
      :title="typeof item.key === 'string' ? item.label : undefined"
      :aria-current="item.key === current ? 'page' : undefined"
    >{{ item.text }}</component>
  </nav>
</template>

<style scoped>
.pages {
  display: flex;
  justify-content: center;
  gap: 4px;
}

/* .page a:not(.btn)의 링크 색과 밑줄보다 우선하도록 .pages를 함께 쓴다. */
.pages .pages__item.pages__item {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: 0 1 44px;
  min-width: 0;
  min-height: 44px;
  padding: 0;
  border: 0;
  border-radius: var(--radius);
  background: none;
  color: var(--ink);
  font: 500 var(--fs-body)/1 var(--font-sans);
  font-variant-numeric: tabular-nums;
  text-decoration: none;
  cursor: pointer;
}

.pages .pages__item--arrow.pages__item--arrow {
  padding-bottom: 3px;
  font-size: 24px;
}

.pages .pages__item.pages__item:hover:not(:disabled) {
  background: var(--brand-tint);
}

.pages .pages__item.pages__item[aria-current='page'] {
  background: var(--brand);
  color: var(--on-brand);
  font-weight: 700;
}

.pages .pages__item.pages__item:disabled {
  color: var(--line-strong);
  opacity: 0.5;
  cursor: default;
}
</style>
