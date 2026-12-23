<script setup>
import { computed } from 'vue'
import { findVerdict } from './requests/verdicts'

// 결과의 비율. 막대의 색만으로 구분하지 않도록 아래에 모양, 글자, 개수를 함께 적는다.
const props = defineProps({
  // [{ tone, label, count }]. tone은 block, review, unknown, pass
  segments: { type: Array, required: true },
  // 분석 결과처럼 개수가 핵심인 화면에서 숫자를 크게 보여준다.
  large: { type: Boolean, default: false },
})
const shown = computed(() => props.segments.filter(({ count }) => count > 0))
</script>

<template>
  <div v-if="shown.length" class="status-bar" :class="{ 'status-bar--large': large }">
    <div class="bar" aria-hidden="true">
      <span v-for="item in shown" :key="item.label" :class="`v-${item.tone}`" :style="{ flexGrow: item.count }" />
    </div>
    <ul class="legend">
      <li v-for="item in shown" :key="item.label" :class="`v-${item.tone}`">
        <svg viewBox="0 0 16 16" fill="currentColor" fill-rule="evenodd" aria-hidden="true">
          <path :d="findVerdict(item.tone).icon" />
        </svg>
        {{ item.label }} <strong>{{ item.count }}개</strong>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.status-bar { display: grid; gap: 8px; }
.bar { display: flex; gap: 2px; height: 10px; overflow: hidden; border-radius: 5px; }
/* 한 개뿐인 결과도 보이도록 최소 너비를 준다. */
.bar span { flex: 1 0 6px; background: var(--v); }
.legend { display: flex; flex-wrap: wrap; gap: 4px 16px; font-size: var(--fs-tag); font-weight: 600; }
.legend li { display: inline-flex; align-items: center; gap: 6px; color: var(--v); }
.legend svg { width: var(--icon-tag); height: var(--icon-tag); flex: none; }
.legend strong { font-weight: inherit; }
@media (min-width: 1012px) {
  .bar { height: 16px; border-radius: 8px; }
  .legend { gap: 6px 24px; }
  .status-bar--large .legend { gap: 4px 36px; font-size: var(--fs-body); }
  .status-bar--large .legend strong { font-size: var(--fs-key); font-weight: 800; line-height: 1.3; }
  .status-bar--large .legend svg { width: 26px; height: 26px; }
}
@media (prefers-reduced-motion: no-preference) {
  .bar { animation: grow .5s ease-out; transform-origin: left; }
}
@keyframes grow { from { transform: scaleX(0); } }
</style>
