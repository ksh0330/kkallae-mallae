<script setup>
import { findVerdict } from '@/views/projects/requests/verdicts'

// 판정 색과 모양은 assets/base.css의 규칙을 따른다. 색만으로 구분하지 않도록 모양과 글자를 함께 쓴다.
defineProps({
  tone: { type: String, required: true }, // block, review, unknown, pass
})

</script>

<template>
  <span class="tag" :class="`v-${tone}`">
    <svg viewBox="0 0 16 16" fill="currentColor" fill-rule="evenodd" aria-hidden="true">
      <path :d="findVerdict(tone).icon" />
    </svg>
    <span><slot /></span>
  </span>
</template>
