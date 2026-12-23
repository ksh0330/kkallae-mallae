<script setup>
import AppIcon from '@/components/AppIcon.vue'
import { STATUS_ICONS, STATUS_LABELS } from './verdicts'

// 요청의 처리 상태. 판정(옅은 바탕)과 헷갈리지 않게 대기는 테두리, 처리한 것은 채운 색과 둥근 모양을 쓴다.
defineProps({
  status: { type: String, required: true },
})
</script>

<template>
  <span class="status" :class="`status--${status}`">
    <AppIcon :name="STATUS_ICONS[status]" :size="16" />{{ STATUS_LABELS[status] }}
  </span>
</template>

<style scoped>
.status { display: inline-flex; align-items: center; gap: 4px; padding: 2px 10px; border-radius: 99px; font-size: var(--fs-tag); line-height: 1.5; font-weight: 700; white-space: nowrap; }
.status--pending { box-shadow: inset 0 0 0 2px #6d46c4; background: var(--ground); color: #5b3aa6; }
.status--approved { background: #1f5fbf; color: #fff; }
.status--cancelled { box-shadow: inset 0 0 0 1px var(--line-strong); background: var(--ground); color: var(--ink-2); }
.status--rejected { background: #4b5563; color: #fff; }
</style>
