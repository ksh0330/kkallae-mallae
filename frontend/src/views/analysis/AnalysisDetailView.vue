<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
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
import NextSteps from '@/views/projects/NextSteps.vue'
import StatusBar from '@/views/projects/StatusBar.vue'
import AnalysisComparison from './AnalysisComparison.vue'
import AnalysisItemList from './AnalysisItemList.vue'
import PinAdvice from './PinAdvice.vue'
import PlanComparison from './PlanComparison.vue'
import { ANALYSIS_STEPS, PLATFORM, formatTime, runErrorMessage, runHeadline } from './labels'
import { resultSegments, resultStatus, resultSteps } from './resultSteps'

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

const headline = computed(() =>
  run.value.status === 'failed' ? runErrorMessage(run.value.error_code) : runHeadline(run.value),
)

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
    <p class="headline"><SentenceLines :text="headline" /></p>
    <StatusBar :segments="resultSegments(run)" large />
    <p v-if="run.status !== 'failed'" class="lines small muted">
      <span>공개된 취약점 목록(OSV)과 비교한 결과입니다. </span>
      <span>취약점은 공격에 쓰일 수 있는 보안상의 결함입니다. </span>
      <span>찾지 못했다고 해서 안전하다는 뜻은 아닙니다. </span>
    </p>
    <p class="info-tags">
      <span v-if="run.status !== 'failed'" class="info-tag">분석 완료</span>
      <span v-if="environment" class="info-tag">{{ environment }}</span>
      <span class="info-tag">{{ formatTime(run.completed_at || run.created_at) }}</span>
    </p>
    <div class="links">
      <button class="btn btn--main" type="button" :disabled="rerunning" @click="analyseAgain">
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
    <PinAdvice v-if="run.status !== 'failed'" :key="run.id" :run="run" />
    <NextSteps :steps="resultSteps(run)" />
    <AiExplanation :key="run.id" target="analysis" :target-id="run.id" />

    <AnalysisComparison v-if="run.comparison" :comparison="run.comparison" />
    <PlanComparison v-if="run.plans.length" :plans="run.plans" :items="run.items" />
    <AnalysisItemList v-if="run.items.length" :items="run.items" :unpinned="run.unpinned" />
  </div>
</template>

<style scoped>
.headline {
  font-size: var(--fs-lead);
  font-weight: 700;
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
