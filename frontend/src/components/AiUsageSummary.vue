<script setup>
import { computed } from 'vue'
import { aiUsage } from '@/api/ai'
import { AI_PROVIDERS, aiKey } from '@/api/aiKey'
import { formatDateTime } from '@/views/projects/format'

const ownName = computed(() => AI_PROVIDERS.find((item) => item.value === aiKey.value?.provider)?.label)

// 상단 말풍선과 좁은 화면의 메뉴에서 함께 쓰는 짧은 요약
const percent = computed(() =>
  aiUsage.value?.limit ? Math.max(0, Math.min(100, (aiUsage.value.remaining / aiUsage.value.limit) * 100)) : 0,
)
</script>

<template>
  <div v-if="aiKey" class="ai">
    <p class="ai__left">내 <strong>{{ ownName }}</strong> 키 사용 중</p>
    <p class="small muted">하루 횟수는 줄지 않습니다.</p>
    <RouterLink class="ai__more" :to="{ name: 'account' }">키 관리</RouterLink>
  </div>
  <div v-else-if="aiUsage" class="ai">
    <p class="ai__left">AI <strong>{{ aiUsage.remaining }}번</strong> 남음 <span class="muted">/ {{ aiUsage.limit }}번</span></p>
    <div class="ai__bar" aria-hidden="true"><span :style="{ width: `${percent}%` }" /></div>
    <p v-if="aiUsage.next_at" class="small muted">{{ formatDateTime(aiUsage.next_at) }}에 1번 다시 생깁니다.</p>
    <p class="small muted">1번씩 쓰는 기능: 프로젝트 제안·추천, 패키지 추천, AI 쉬운 설명</p>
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
