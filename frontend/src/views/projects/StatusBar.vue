<script setup>
import { computed } from 'vue'
import { findVerdict } from './requests/verdicts'

// 결과의 비율. 막대의 색만으로 구분하지 않도록 아래에 모양, 글자, 개수를 함께 적는다.
const props = defineProps({
  // [{ tone, label, count }]. tone은 block, review, unknown, pass
  segments: { type: Array, required: true },
})
const shown = computed(() => props.segments.filter(({ count }) => count > 0))
</script>

<template>
  <div v-if="shown.length" class="status-bar">
    <div class="bar" aria-hidden="true">
      <span v-for="item in shown" :key="item.label" :class="`v-${item.tone}`" :style="{ flexGrow: item.count }" />
    </div>
    <ul class="legend">
      <li v-for="item in shown" :key="item.label" :class="`v-${item.tone}`">
        <svg viewBox="0 0 16 16" fill="currentColor" fill-rule="evenodd" aria-hidden="true">
          <path :d="findVerdict(item.tone).icon" />
        </svg>
        {{ item.label }} {{ item.count }}개
      </li>
    </ul>
  </div>
</template>

<style scoped>
.status-bar { display: grid; gap: 8px; }
.bar { display: flex; gap: 2px; height: 10px; overflow: hidden; border-radius: 5px; }
/* 한 개뿐인 결과도 보이도록 최소 너비를 준다. */
.bar span { flex: 1 0 6px; background: var(--v); }
.legend { display: flex; flex-wrap: wrap; gap: 4px 16px; font-size: 14px; font-weight: 600; }
.legend li { display: inline-flex; align-items: center; gap: 6px; color: var(--v); }
.legend svg { width: 14px; height: 14px; flex: none; }
@media (prefers-reduced-motion: no-preference) {
  .bar { animation: grow .5s ease-out; transform-origin: left; }
}
@keyframes grow { from { transform: scaleX(0); } }
</style>
