<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { isExplanationEnabled } from '@/api/ai'
import apiClient from '@/api/client'
import { getAnalysisReport } from '@/api/projects'
import AiExplanation from '@/components/AiExplanation.vue'
import AppIcon from '@/components/AppIcon.vue'
import AppSkeleton from '@/components/AppSkeleton.vue'
import BackLink from '@/components/BackLink.vue'
import ErrorText from '@/components/ErrorText.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import TaskProgress from '@/components/TaskProgress.vue'
import { saveFile } from '@/composables/saveFile'
import { useSubmit } from '@/composables/useSubmit'
import { showToast } from '@/composables/useToast'
import StatusTag from '@/views/packages/StatusTag.vue'
import { unreadPackages } from '@/views/projects/dependencyFile'
import NextSteps from '@/views/projects/NextSteps.vue'
import StatusBar from '@/views/projects/StatusBar.vue'
import UnreadItems from '@/views/projects/UnreadItems.vue'
import AnalysisComparison from './AnalysisComparison.vue'
import AnalysisItemList from './AnalysisItemList.vue'
import PinAdvice from './PinAdvice.vue'
import PlanComparison from './PlanComparison.vue'
import { ANALYSIS_STEPS, PLATFORM, advisoriesInPlans, formatTime, runErrorMessage, unpinnedLines } from './labels'
import { planChanges, resultSegments, resultStatus, resultSteps } from './resultSteps'

const props = defineProps({
  analysisId: {
    type: String,
    required: true,
  },
})

// 분석은 서버에서 동기로 실행되어 공통 제한 시간(15초)보다 오래 걸릴 수 있다.
const ANALYSIS_TIMEOUT = 120000

const router = useRouter()
const run = ref(null)
const loading = ref(false)
const error = ref(null)
const rerunning = ref(false)
const rerunError = ref('')
let latest = 0

const environment = computed(() => {
  const { python_version: python, platforms = [] } = run.value?.environment || {}
  return python ? `Python ${python}, ${platforms.map((name) => PLATFORM[name] || name).join(', ')}` : ''
})

// 개수는 막대에서 보여주므로 막대로 알 수 없는 것만 적는다.
const headline = computed(() =>
  run.value.status === 'failed' ? runErrorMessage(run.value.error_code) : advisoriesInPlans(run.value),
)

// AI 추천 구역. 바꿀 버전 안이 있으면 취약점을 먼저 해결하고 그다음에 버전을 고정한다.
const hasAi = ref(false)
isExplanationEnabled().then((value) => (hasAi.value = value))
const isAnalysed = computed(() => run.value.status !== 'failed')
const hasUnpinned = computed(() => isAnalysed.value && unpinnedLines(run.value).length > 0)
const unreadCount = computed(() => unreadPackages(run.value.source_file).length)
const canPin = computed(() => hasUnpinned.value && !planChanges(run.value))

function describe(failure) {
  const status = failure.response?.status
  if (status === 401) return { text: '로그인이 필요합니다.', login: true }
  if (status === 404) return { text: '분석 결과가 없거나 볼 권한이 없습니다.' }
  return { text: '분석 결과를 불러오지 못했습니다. 연결을 확인하고 다시 시도하세요.', retry: true }
}

async function load() {
  const request = ++latest
  loading.value = true
  error.value = null
  rerunError.value = ''
  report.message.value = ''
  run.value = null
  try {
    const { data } = await apiClient.get(`/analyses/${encodeURIComponent(props.analysisId)}/`)
    if (request === latest) run.value = data
  } catch (failure) {
    if (request === latest) error.value = describe(failure)
  } finally {
    if (request === latest) loading.value = false
  }
}

async function analyseAgain() {
  const from = props.analysisId
  rerunning.value = true
  rerunError.value = ''
  try {
    const { data } = await apiClient.post(`/projects/${run.value.project.id}/analyses/`, {}, {
      timeout: ANALYSIS_TIMEOUT,
    })
    if (from === props.analysisId) router.push({ name: 'analysis-detail', params: { analysisId: data.id } })
  } catch (failure) {
    rerunError.value =
      failure.response?.data?.error?.details?.dependency_file?.[0] ||
      '다시 분석하지 못했습니다. 잠시 후 다시 시도하세요.'
  } finally {
    rerunning.value = false
  }
}

const report = useSubmit(async () => {
  const { id } = run.value
  const { data } = await getAnalysisReport(id)
  saveFile(data, `depverdict-analysis-${id}.md`, 'text/markdown')
  showToast('보고서를 내려받았습니다.')
})

watch(() => props.analysisId, load, { immediate: true })
</script>

<template>
  <AppSkeleton v-if="loading" kind="analysis" />

  <div v-else-if="error" class="state state--error stack" role="alert">
    <p>{{ error.text }}</p>
    <p v-if="error.login"><RouterLink to="/login">로그인</RouterLink></p>
    <p v-if="!error.login && !error.retry"><RouterLink class="btn" :to="{ name: 'project-list' }">내 프로젝트로 가기</RouterLink></p>
    <p v-if="error.retry"><button class="btn" type="button" @click="load">다시 시도</button></p>
  </div>

  <div v-else-if="run" class="stack">
    <BackLink :to="{ name: 'project-detail', params: { projectId: run.project.id } }">{{ run.project.name }}</BackLink>
    <h1 class="h1">분석 결과</h1>
    <p class="result">
      <StatusTag v-if="resultStatus(run).tone" :tone="resultStatus(run).tone">{{ resultStatus(run).text }}</StatusTag>
      <strong v-else>{{ resultStatus(run).text }}</strong>
    </p>
    <StatusBar :segments="resultSegments(run)" large />
    <p v-if="headline"><SentenceLines :text="headline" /></p>
    <p class="info-tags">
      <span v-if="environment" class="info-tag">{{ environment }}</span>
      <span v-if="run.source_file?.format" class="info-tag">{{ run.source_file.format }}에서 읽음</span>
      <span class="info-tag">{{ formatTime(run.completed_at || run.created_at) }}</span>
    </p>
    <div class="links">
      <button class="btn" type="button" :disabled="rerunning" @click="analyseAgain">
        <span v-if="rerunning" class="spinner" aria-hidden="true" /><AppIcon v-else name="refresh" />{{ rerunning ? '분석하는 중' : '최신 파일로 다시 분석' }}
      </button>
      <button v-if="run.status !== 'failed'" class="btn" type="button" :disabled="report.isPending.value" @click="report.submit()">
        <span v-if="report.isPending.value" class="spinner" aria-hidden="true" /><AppIcon v-else name="download" />{{ report.isPending.value ? '받는 중' : '보고서 내려받기' }}
      </button>
      <RouterLink v-if="run.previous_run" :to="{ name: 'analysis-detail', params: { analysisId: run.previous_run } }">
        이전 분석 보기
      </RouterLink>
    </div>
    <ErrorText v-if="report.message.value">보고서를 내려받지 못했습니다. 잠시 후 다시 시도하세요.</ErrorText>
    <TaskProgress
      :pending="rerunning"
      title="최신 파일을 분석하는 중"
      :steps="ANALYSIS_STEPS"
      :error="rerunError"
      @retry="analyseAgain"
    />
    <AnalysisComparison v-if="run.comparison" :comparison="run.comparison" />
    <NextSteps :steps="resultSteps(run)" />

    <section v-if="run.items.length" class="group" aria-labelledby="confirmed-title">
      <h2 id="confirmed-title" class="group__title">확인된 결과</h2>
      <p class="lines small muted">
        <span>PyPI와 공개된 취약점 목록(OSV)에서 조회하고 정해진 규칙으로 판정했습니다. </span>
        <span>찾지 못했다고 해서 안전하다는 뜻은 아닙니다. </span>
      </p>
      <PlanComparison v-if="run.plans.length" :plans="run.plans" :items="run.items" :run="run" />
      <AnalysisItemList
        :items="run.items"
        :unpinned="run.unpinned"
        :show-lines="!run.source_file?.format"
        :pin-help="canPin ? '고정할 버전 추천받기' : ''"
        :unknown-help="hasAi ? 'AI 설명으로 확인할 일 보기' : ''"
      />
      <section v-if="run.source_file?.unread.length" id="unread" class="section stack" aria-labelledby="unread-title">
        <h3 id="unread-title" class="h2">파일에서 읽지 못한 항목</h3>
        <p v-if="unreadCount">패키지 {{ unreadCount }}개는 분석에 들어가지 않아 위 결과에 없습니다.</p>
        <UnreadItems :unread="run.source_file.unread" />
      </section>
    </section>

    <section v-if="isAnalysed && (hasUnpinned || hasAi)" id="ai" class="group group--ai" aria-labelledby="ai-title">
      <h2 id="ai-title" class="group__title"><AppIcon name="spark" :size="32" />AI 추천</h2>
      <p class="small muted">AI의 제안은 틀릴 수 있습니다. 결정은 팀이 합니다.</p>
      <PinAdvice v-if="canPin" :key="run.id" :run="run" />
      <p v-else-if="hasUnpinned">취약점을 먼저 해결하면 고정할 버전을 추천받을 수 있습니다.</p>
      <AiExplanation :key="run.id" target="analysis" :target-id="run.id" />
    </section>
  </div>
</template>

<style scoped>
/* 확인된 결과와 AI 추천을 제목과 바탕으로 나눈다. */
.group {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 12px;
  margin-top: 28px;
  scroll-margin-top: calc(var(--topbar) + 16px);
}

.group__title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: var(--fs-h1);
  line-height: 1.25;
  font-weight: 800;
  letter-spacing: -0.02em;
}

.group--ai {
  padding: clamp(18px, 2.4vw, 36px);
  border: 2px solid var(--brand);
  border-radius: 16px;
}

.group--ai .group__title {
  color: var(--brand);
}

@media (min-width: 1012px) {
  .result :is(.tag, strong) {
    font-size: var(--fs-key);
    line-height: 1.35;
    font-weight: 800;
  }

  .result .tag :deep(svg) {
    width: 32px;
    height: 32px;
  }
}

.links {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 16px;
}
</style>
