<script setup>
import { computed } from 'vue'
import { findVerdict } from './verdicts'

const props = defineProps({
  value: { type: String, required: true },
})
const verdict = computed(() => findVerdict(props.value))
</script>

<template>
  <svg viewBox="0 0 16 16" fill="currentColor" fill-rule="evenodd" aria-hidden="true">
    <path :d="verdict.icon" />
  </svg>
  {{ verdict.label }}
</template>
