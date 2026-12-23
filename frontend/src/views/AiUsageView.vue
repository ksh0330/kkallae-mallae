<script setup>
import { computed, onMounted, ref } from 'vue'
import { getAiUsage } from '@/api/ai'
import { parseApiError } from '@/api/errors'
import AppIcon from '@/components/AppIcon.vue'
import AppSkeleton from '@/components/AppSkeleton.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import { formatDateTime } from './projects/format'

const usage = ref(null)
const isLoading = ref(true)
const errorMessage = ref('')
const percent = computed(() =>
  usage.value.limit ? Math.min(100, (usage.value.used / usage.value.limit) * 100) : 100,
)

const COUNTED = [
  ['프로젝트 제안받기', '만들고 싶은 서비스를 적으면 이름, 기능, 패키지를 세 가지로 제안'],
  ['내게 맞는 프로젝트 추천받기', '내 프로젝트나 관심 분야에 맞는 새 프로젝트를 다섯 가지까지 추천'],
  ['기능에 맞는 패키지 추천받기', '추가할 기능을 적으면 어울리는 패키지를 추천'],
  ['AI 쉬운 설명', '분석 결과와 추가 요청의 판정을 쉬운 말로 설명'],
]
const FREE = [
  ['패키지 판정과 취약점 분석', '판정은 AI가 아니라 PyPI와 OSV의 데이터로 계산'],
  ['용도별 패키지 목록', '미리 준비한 목록에서 고르기'],
  ['패키지 검색과 자동완성', '이름이나 용도로 찾기'],
  ['이미 만든 설명과 제안 다시 보기', '같은 내용이면 저장한 답을 다시 표시'],
]
const QUESTIONS = [
  ['횟수는 언제 다시 생기나요?', 'AI를 쓰고 24시간이 지날 때마다 1번씩 다시 생깁니다. 자정에 한꺼번에 생기지는 않습니다.'],
  ['답을 받지 못해도 횟수가 줄어드나요?', '네. AI에 요청을 보냈다면 답을 받지 못했어도 1번으로 셉니다.'],
  ['한도를 늘릴 수 있나요?', '지금은 늘릴 수 없습니다. 이 서비스에는 결제나 유료 기능이 없습니다.'],
  ['한도가 남았는데 쓸 수 없다고 나와요.', '서비스 전체에도 하루 한도가 있습니다. 사용이 많은 날에는 시간이 지난 뒤 다시 시도해 주세요.'],
]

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
    <p class="lines muted">
      <span>여러 사람이 함께 쓰는 서비스라 계정마다 AI 사용 횟수에 한도가 있습니다. </span>
      <span>한도는 모든 계정이 같습니다. </span>
    </p>

    <AppSkeleton v-if="isLoading" kind="rows" />
    <div v-else-if="errorMessage" class="state state--error stack" role="alert">
      <p>{{ errorMessage }}</p>
      <button class="btn" type="button" @click="load">다시 시도</button>
    </div>
    <section v-else class="panel usage" aria-labelledby="usage-heading">
      <h2 id="usage-heading" class="h2">최근 24시간 사용량</h2>
      <p class="left"><strong>{{ usage.remaining }}번</strong> 남음</p>
      <div class="bar" aria-hidden="true"><span :style="{ width: `${percent}%` }" /></div>
      <p>{{ usage.limit }}번 중 {{ usage.used }}번 사용</p>
      <p class="lines" v-if="!usage.enabled">
        <span>지금은 AI 기능이 꺼져 있습니다. </span>
        <span>다른 기능은 모두 쓸 수 있습니다. </span>
      </p>
      <p class="lines" v-else-if="usage.is_service_full">
        <span>지금은 전체 사용량이 많아 AI를 잠시 쓸 수 없습니다. </span>
        <span>다른 기능은 모두 쓸 수 있습니다. </span>
      </p>
      <p v-if="usage.next_at" class="small muted">
        {{ formatDateTime(usage.next_at) }}에 {{ usage.remaining ? '1번을 더 쓸 수 있습니다.' : '다시 쓸 수 있습니다.' }}
      </p>
    </section>

    <div class="columns">
      <section class="section stack">
        <h2 class="h2">횟수가 줄어드는 기능</h2>
        <p class="small muted">한 번 누를 때마다 1번을 씁니다.</p>
        <ul>
          <li v-for="[name, text] in COUNTED" :key="name" class="item">
            <AppIcon name="spark" />
            <span><strong>{{ name }}</strong><span class="small muted what">{{ text }}</span></span>
          </li>
        </ul>
      </section>
      <section class="section stack">
        <h2 class="h2">횟수와 관계없이 쓰는 기능</h2>
        <p class="small muted">한도를 다 써도 그대로 쓸 수 있습니다.</p>
        <ul>
          <li v-for="[name, text] in FREE" :key="name" class="item">
            <AppIcon name="check" />
            <span><strong>{{ name }}</strong><span class="small muted what">{{ text }}</span></span>
          </li>
        </ul>
      </section>
    </div>

    <section class="section stack">
      <h2 class="h2">자주 묻는 질문</h2>
      <div>
        <details v-for="[question, answer] in QUESTIONS" :key="question" class="more faq">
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

.columns {
  display: grid;
  margin-top: 16px;
}

.item {
  display: flex;
  gap: 12px;
  padding-block: 12px;
  border-bottom: 1px solid var(--line);
}

.item .app-icon {
  margin-top: 2px;
  color: var(--brand);
}

.what {
  display: block;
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

@media (min-width: 768px) {
  .columns {
    grid-template-columns: 1fr 1fr;
    column-gap: 56px;
  }
}
</style>
