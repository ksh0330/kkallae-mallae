<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import apiClient from '@/api/client'
import AnalysisItemList from './AnalysisItemList.vue'
import PlanComparison from './PlanComparison.vue'
import { PLATFORM, RUN_STATUS, formatTime, runErrorMessage } from './labels'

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

const headline = computed(() => {
  const { items, affected, unknown, not_evaluated: skipped } = run.value.summary
  const unconfirmed = unknown + skipped
  const first = affected
    ? `패키지 ${items}개 중 ${affected}개에서 알려진 취약점을 찾았습니다.`
    : unconfirmed
      ? `확인한 패키지에서는 알려진 취약점을 찾지 못했습니다.`
      : `패키지 ${items}개에서 알려진 취약점을 찾지 못했습니다.`
  return unconfirmed ? `${first} ${unconfirmed}개는 확인하지 못했습니다.` : first
})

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

watch(() => props.analysisId, load, { immediate: true })
</script>

<template>
  <section v-if="loading" class="page-card" role="status">분석 결과를 불러오는 중입니다.</section>

  <section v-else-if="error" class="page-card" role="alert">
    <h1 class="page-title">분석 결과를 볼 수 없습니다</h1>
    <p class="page-subtitle">{{ error.text }}</p>
    <RouterLink v-if="error.login" to="/login">로그인</RouterLink>
    <button v-if="error.retry" type="button" @click="load">다시 시도</button>
  </section>

  <div v-else-if="run" class="stack">
    <section class="page-card">
      <div class="head">
        <h1 class="page-title">{{ run.project.name }} 분석 결과</h1>
        <span class="badge" :class="`badge-${RUN_STATUS[run.status].tone}`">{{ RUN_STATUS[run.status].text }}</span>
      </div>
      <p class="headline">
        {{ run.status === 'failed' ? runErrorMessage(run.error_code) : headline }}
      </p>
      <dl>
        <div>
          <dt>팀 환경</dt>
          <dd>{{ environment }}</dd>
        </div>
        <div>
          <dt>분석 시각</dt>
          <dd>{{ formatTime(run.completed_at || run.created_at) }}</dd>
        </div>
      </dl>
      <div class="actions">
        <button type="button" :disabled="rerunning" @click="analyseAgain">
          {{ rerunning ? '분석하는 중' : '최신 파일로 다시 분석' }}
        </button>
        <RouterLink :to="{ name: 'project-detail', params: { projectId: run.project.id } }">프로젝트로 이동</RouterLink>
        <RouterLink v-if="run.previous_run" :to="{ name: 'analysis-detail', params: { analysisId: run.previous_run } }">
          이전 분석 보기
        </RouterLink>
      </div>
      <p v-if="rerunError" class="error" role="alert">{{ rerunError }}</p>
    </section>

    <PlanComparison v-if="run.plans.length" :plans="run.plans" :items="run.items" />
    <AnalysisItemList v-if="run.items.length" :items="run.items" />
  </div>
</template>

<style scoped>
.stack {
  display: grid;
  gap: 1.25rem;
  /* 넓은 표가 화면 전체를 밀지 않게 한다. */
  grid-template-columns: minmax(0, 1fr);
}

.head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.25rem 0.75rem;
}

.head .page-title {
  margin: 0;
  overflow-wrap: anywhere;
}

.headline {
  margin: 0.5rem 0 1rem;
  font-size: 1.1rem;
  max-width: 60ch;
}

dl {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem 2.5rem;
  margin: 0 0 1.25rem;
}

dt {
  font-size: 0.82rem;
  color: var(--color-text-muted);
}

dd {
  margin: 0;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem 1.25rem;
}

button {
  padding: 0.55rem 1rem;
  border: 0;
  border-radius: var(--radius-md);
  background: var(--color-primary);
  color: #fff;
  font: inherit;
  font-weight: 600;
  cursor: pointer;
}

button:hover:not(:disabled) {
  background: var(--color-primary-hover);
}

button:disabled {
  opacity: 0.65;
  cursor: progress;
}

button:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.error {
  margin: 0.75rem 0 0;
  color: var(--color-danger);
}
</style>
