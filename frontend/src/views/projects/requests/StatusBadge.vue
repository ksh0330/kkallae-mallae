<script setup>
import AppIcon from '@/components/AppIcon.vue'
import { STATUS_ICONS, STATUS_LABELS } from './verdicts'

// 요청의 처리 상태. 판정 색(빨강·노랑·회색·초록)과 겹치지 않는 색과 둥근 모양을 쓴다.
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
.status--pending { background: #efeafc; color: #5b3aa6; }
.status--approved { background: #def3f5; color: #0b626b; }
.status--rejected { background: #fbe7f0; color: #96295c; }
</style>
