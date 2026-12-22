<script setup>
import { ref, watch } from 'vue'
import { getAiUsage } from '@/api/ai'

// AI 버튼 옆에 남은 횟수를 보여준다. refreshKey가 바뀌면 다시 조회한다.
const props = defineProps({
  refreshKey: { type: Boolean, default: false },
})
const usage = ref(null)

async function load() {
  try {
    usage.value = (await getAiUsage()).data
  } catch {
    // 횟수를 알 수 없어도 AI 기능은 쓸 수 있다. 제한은 서버가 확인한다.
    usage.value = null
  }
}

watch(() => props.refreshKey, (isPending) => !isPending && load(), { immediate: true })
</script>

<template>
  <p class="small muted">
    <template v-if="usage">AI를 {{ usage.remaining }}번 더 쓸 수 있습니다. </template>
    <RouterLink :to="{ name: 'ai-usage' }">AI 사용 한도 보기</RouterLink>
  </p>
</template>
