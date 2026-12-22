<script setup>
// 판정 색과 모양은 assets/base.css의 규칙을 따른다. 색만으로 구분하지 않도록 모양과 글자를 함께 쓴다.
defineProps({
  tone: { type: String, required: true }, // block, review, unknown, pass
})

const SHAPES = {
  block: 'M5 1.5h6L14.5 5v6L11 14.5H5L1.5 11V5z',
  review: 'M8 1.5 15 14H1z',
  unknown: 'M8 1.5 14.5 8 8 14.5 1.5 8z',
  pass: 'M8 1.5a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13z',
}
</script>

<template>
  <span class="tag" :class="`v-${tone}`">
    <svg viewBox="0 0 16 16" aria-hidden="true"><path :d="SHAPES[tone]" fill="currentColor" /></svg>
    <span><slot /></span>
  </span>
</template>
