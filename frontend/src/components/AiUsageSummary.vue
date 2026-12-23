<script setup>
import { computed } from 'vue'
import { aiUsage } from '@/api/ai'
import { aiKey } from '@/api/aiKey'
import { refillText } from '@/composables/aiRefill'

// 상단 말풍선과 좁은 화면의 메뉴에서 함께 쓰는 짧은 요약
const percent = computed(() =>
  aiUsage.value?.limit ? Math.max(0, Math.min(100, (aiUsage.value.remaining / aiUsage.value.limit) * 100)) : 0,
)
const ownToday = computed(() => aiUsage.value?.own_key?.requests_today)
</script>

<template>
  <div v-if="aiKey" class="ai">
    <p class="ai__left">내 키 사용 중<template v-if="ownToday != null"> · 오늘 <strong>{{ ownToday }}번</strong></template></p>
    <RouterLink class="ai__more" :to="{ name: 'account' }">키 관리</RouterLink>
  </div>
  <div v-else-if="aiUsage" class="ai">
    <p class="ai__left">AI <strong>{{ aiUsage.remaining }}회</strong> 남음</p>
    <div class="ai__bar" aria-hidden="true"><span :style="{ width: `${percent}%` }" /></div>
    <p v-if="refillText(aiUsage)" class="small muted">{{ refillText(aiUsage) }}</p>
    <RouterLink class="ai__more" :to="{ name: 'ai-usage' }">자세히</RouterLink>
  </div>
</template>

<style scoped>
.ai { display: grid; gap: 8px; text-align: left; }
.ai p { margin: 0; }
.ai__left strong { color: var(--brand); font-size: var(--fs-lead); }
.ai__bar { height: 8px; overflow: hidden; border-radius: 4px; background: var(--line); }
.ai__bar span { display: block; height: 100%; background: var(--brand); }
.ai__more { display: inline-flex; align-items: center; justify-self: start; min-height: 40px; color: var(--brand); font-weight: 700; }
</style>
