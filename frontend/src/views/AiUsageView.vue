<script setup>
import { computed, onMounted, ref } from 'vue'
import { canUseAi, getAiUsage } from '@/api/ai'
import { aiKey } from '@/api/aiKey'
import { parseApiError } from '@/api/errors'
import AppSkeleton from '@/components/AppSkeleton.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import { refillText } from '@/composables/aiRefill'

const usage = ref(null)
const isLoading = ref(true)
const errorMessage = ref('')
const percent = computed(() =>
  usage.value.limit ? Math.max(0, Math.min(100, (usage.value.remaining / usage.value.limit) * 100)) : 0,
)

const questions = computed(() => [
  ['횟수는 언제 다시 생기나요?', usage.value?.resets_at
    ? `매일 밤 12시(한국 시간)에 ${usage.value.limit}회로 초기화됩니다.`
    : 'AI를 쓰고 24시간이 지날 때마다 1회씩 다시 생깁니다.'],
  ['어떤 기능에서 횟수가 줄어드나요?', '프로젝트 제안과 추천, 패키지 추천, AI 쉬운 설명입니다. AI에 요청을 보냈다면 답을 받지 못해도 1회로 셉니다.'],
  ['횟수 없이 쓰는 기능은 무엇인가요?', '판정과 취약점 분석, 패키지 검색, 저장해 둔 설명 다시 보기는 횟수가 줄지 않습니다.'],
  ['한도를 늘릴 수 있나요?', '내 정보에서 본인의 AI 키를 등록하면 이 횟수를 쓰지 않습니다. 요금은 그 키의 계정에 청구됩니다.'],
  ['횟수가 남았는데 쓸 수 없다고 나와요.', '서비스 전체에도 하루 한도가 있습니다. 시간이 지난 뒤 다시 시도해 주세요.'],
])

async function load() {
  isLoading.value = true
  errorMessage.value = ''
  try {
    usage.value = (await getAiUsage()).data
  } catch (error) {
    errorMessage.value = parseApiError(error).message
  } finally {
    isLoading.value = false
  }
}

onMounted(load)
</script>

<template>
  <section class="stack">
    <h1 class="h1">AI 사용 한도</h1>
    <AppSkeleton v-if="isLoading" kind="rows" />
    <div v-else-if="errorMessage" class="state state--error stack" role="alert">
      <p>{{ errorMessage }}</p>
      <button class="btn" type="button" @click="load">다시 시도</button>
    </div>
    <section v-else class="usage" aria-label="남은 횟수">
      <p v-if="aiKey" class="left">내 키 사용 중<template v-if="usage.own_key?.requests_today != null"> · 오늘 <strong>{{ usage.own_key.requests_today }}번</strong></template></p>
      <template v-else>
        <p class="left"><strong>{{ usage.remaining }}회</strong> 남음</p>
        <div class="bar" aria-hidden="true"><span :style="{ width: `${percent}%` }" /></div>
        <p v-if="refillText(usage)" class="muted">{{ refillText(usage) }}</p>
      </template>
      <p class="lines" v-if="!canUseAi(usage)">
        <span>지금은 AI 기능이 꺼져 있습니다. </span>
        <span>{{ usage.own_key_enabled ? '내 정보에서 내 AI 키를 등록하면 쓸 수 있습니다.' : '다른 기능은 모두 쓸 수 있습니다.' }} </span>
      </p>
      <p class="lines" v-else-if="usage.is_service_full && !aiKey">
        <span>지금은 전체 사용량이 많아 AI를 잠시 쓸 수 없습니다. </span>
        <span>다른 기능은 모두 쓸 수 있습니다. </span>
      </p>
    </section>

    <section class="section stack">
      <h2 class="h2">자주 묻는 질문</h2>
      <div>
        <details v-for="[question, answer] in questions" :key="question" class="more faq">
          <summary>{{ question }}</summary>
          <p class="answer muted"><SentenceLines :text="answer" /></p>
        </details>
      </div>
    </section>
  </section>
</template>

<style scoped>
.usage {
  display: grid;
  gap: 8px;
  max-width: 640px;
}

.left {
  font-size: var(--fs-lead);
}

.left strong {
  color: var(--brand);
  font-size: 36px;
  line-height: 1.2;
}

.bar {
  height: 10px;
  overflow: hidden;
  border-radius: 5px;
  background: var(--line);
}

.bar span {
  display: block;
  height: 100%;
  background: var(--brand);
}

.faq {
  border-bottom: 1px solid var(--line);
  font-size: var(--fs-lead);
}

.faq > summary {
  padding-block: 14px;
}

.answer {
  max-width: 44em;
  padding-bottom: 12px;
}
</style>
