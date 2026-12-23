<script setup>
import { watch } from 'vue'
import { aiUsage as usage, refreshAiUsage } from '@/api/ai'

// AI 버튼 옆에 남은 횟수를 보여준다. refreshKey가 바뀌면 다시 조회한다.
const props = defineProps({
  refreshKey: { type: Boolean, default: false },
})

watch(() => props.refreshKey, (isPending) => !isPending && refreshAiUsage(), { immediate: true })
</script>

<template>
  <p class="small muted">
    <template v-if="usage">AI를 {{ usage.remaining }}번 더 쓸 수 있습니다. </template>
    <RouterLink :to="{ name: 'ai-usage' }">AI 사용 한도 보기</RouterLink>
  </p>
</template>
