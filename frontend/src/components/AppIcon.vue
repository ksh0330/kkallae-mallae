<script setup>
import { computed } from 'vue'
import { icons } from './icons'

const props = defineProps({
  name: { type: String, required: true },
  size: { type: Number, default: 20 },
  filled: { type: Boolean, default: false },
  // 아이콘만으로 뜻을 전할 때만 넣는다. 옆에 글자가 있으면 비워 둔다.
  label: { type: String, default: '' },
})

const paths = computed(() => {
  if (Object.hasOwn(icons, props.name)) return icons[props.name]
  if (import.meta.env.DEV) console.warn(`[AppIcon] 없는 아이콘 이름: ${props.name}`)
  return []
})
</script>

<template>
  <svg
    class="app-icon"
    viewBox="0 0 24 24"
    :width="size"
    :height="size"
    :fill="filled ? 'currentColor' : 'none'"
    stroke="currentColor"
    stroke-width="1.75"
    stroke-linecap="round"
    stroke-linejoin="round"
    focusable="false"
    :role="label ? 'img' : undefined"
    :aria-label="label || undefined"
    :aria-hidden="label ? undefined : 'true'"
  >
    <path v-for="d in paths" :key="d" :d="d" />
  </svg>
</template>

<style scoped>
.app-icon { flex-shrink: 0; }
</style>
