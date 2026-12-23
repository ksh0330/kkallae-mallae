<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { isExplanationEnabled } from '@/api/ai'
import apiClient from '@/api/client'
import { getProject } from '@/api/projects'
import AiExplanation from '@/components/AiExplanation.vue'
import AppIcon from '@/components/AppIcon.vue'
import AppSkeleton from '@/components/AppSkeleton.vue'
import BackLink from '@/components/BackLink.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import TaskProgress from '@/components/TaskProgress.vue'
import StatusTag from '@/views/packages/StatusTag.vue'
import { unreadPackages } from '@/views/projects/dependencyFile'
import FileDownloads from '@/views/projects/FileDownloads.vue'
import NextSteps from '@/views/projects/NextSteps.vue'
import { isSameEnvironment } from '@/views/projects/nextSteps'
import StatusBar from '@/views/projects/StatusBar.vue'
import UnreadItems from '@/views/projects/UnreadItems.vue'
import AnalysisComparison from './AnalysisComparison.vue'
import AnalysisItemList from './AnalysisItemList.vue'
import PinAdvice from './PinAdvice.vue'
import PlanComparison from './PlanComparison.vue'
import {
  ANALYSIS_STEPS, PLATFORM, countAdvisories, formatTime, groupFindings, runErrorMessage, transitiveAffected,
  transitiveSentence, unpinnedLines,
} from './labels'
import { installStatus, resultSegments, resultStatus, resultSteps, unpinnedNote } from './resultSteps'

const props = defineProps({
  analysisId: {
    type: String,
    required: true,
  },
})

// 분석은 서버에서 동기로 실행되어 공통 제한 시간(15초)보다 오래 걸릴 수 있다.
const ANALYSIS_TIMEOUT = 120000

const router = useRouter()
const route = useRoute()
const run = ref(null)
const loading = ref(false)
const error = ref(null)
const rerunning = ref(false)
const rerunError = ref('')
let latest = 0
// 분석한 뒤에 바뀐 것. '' 이면 지금 파일과 환경의 결과다. 확인하지 못하면 ''로 둔다.
const changed = ref('')

async function checkChanged(request) {
  try {
    const { data } = await getProject(run.value.project.id)
    if (request !== latest) return
    const file = data.latest_dependency_file
    changed.value = file?.id !== run.value.dependency_file
      ? '의존성 파일'
      : isSameEnvironment(data, run.value) ? '' : '팀 환경'
  } catch {
    // 적용할 때 파일을 다시 확인한다.
  }
}

const environment = computed(() => {
  const { python_version: python, platforms = [] } = run.value?.environment || {}
  return python ? `Python ${python}, ${platforms.map((name) => PLATFORM[name] || name).join(', ')}` : ''
})

// 개수는 막대에서 보여주므로 막대로 알 수 없는 것만 적는다.
const headline = computed(() =>
  run.value.status === 'failed' ? runErrorMessage(run.value.error_code) : transitiveSentence(run.value),
)

// AI 추천 구역. 바꿀 버전 안이 있으면 취약점을 먼저 해결하고 그다음에 버전을 고정한다.
const hasAi = ref(false)
isExplanationEnabled().then((value) => (hasAi.value = value))
const isAnalysed = computed(() => run.value.status !== 'failed')
const hasUnpinned = computed(() => isAnalysed.value && unpinnedLines(run.value).length > 0)
const unreadCount = computed(() => unreadPackages(run.value.source_file).length)
// OSV에 연결하지 못해 저장해 둔 자료로 본 패키지가 있으면 가장 오래된 확인 시각
const storedAt = computed(() => run.value.items.map((item) => item.stored_checked_at).filter(Boolean).sort()[0])

// 지금 파일의 취약점 수. 같은 취약점의 중복 등록은 하나로 세고, 같은 패키지를 여러 파일에 적었어도 한 번만 센다.
// 버전을 정하지 않은 줄은 지금 설치되는 버전의 것을 센다. 파일에 없지만 같이 설치되는 패키지의 것은 따로 센다.
const transitiveTotal = computed(() =>
  transitiveAffected(run.value).reduce((total, entry) => total + groupFindings(entry.findings).length, 0),
)
const totalAdvisories = computed(() => {
  const counts = new Map()
  for (const item of run.value.items) {
    const found = item.findings.filter((finding) => finding.judgement === 'affected')
    const installed = (run.value.unpinned ?? []).filter(
      (entry) => entry.line_number === item.line_number && entry.security_status === 'affected',
    )
    const count = found.length
      ? new Set(found.map((finding) => finding.group_id)).size
      : countAdvisories(null, [...new Set(installed.flatMap((entry) => entry.evidence_ids))])
    counts.set(item.normalized_name, Math.max(count, counts.get(item.normalized_name) ?? 0))
  }
  return [...counts.values()].reduce((total, count) => total + count, transitiveTotal.value)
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
  changed.value = ''
  try {
    const { data } = await apiClient.get(`/analyses/${encodeURIComponent(props.analysisId)}/`)
    if (request === latest) {
      run.value = data
      checkChanged(request)
    }
  } catch (failure) {
    if (request === latest) error.value = describe(failure)
  } finally {
    if (request === latest) loading.value = false
  }
  // 링크에 적힌 구역은 결과를 그린 뒤에야 생기므로 여기서 옮겨 간다.
  if (request !== latest || !route?.hash) return
  await nextTick()
  document.getElementById(route.hash.slice(1))?.scrollIntoView()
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
    <p v-if="changed" class="stale" role="status">
      <AppIcon name="clock" />분석 후 {{ changed }}이 변경되었습니다.
    </p>
    <div class="result">
      <p>
        <span class="small muted">취약점</span>
        <StatusTag v-if="resultStatus(run).tone" :tone="resultStatus(run).tone">{{ resultStatus(run).text }}</StatusTag>
        <strong v-else>{{ resultStatus(run).text }}</strong>
      </p>
      <p v-if="installStatus(run)">
        <span class="small muted">버전 충돌</span>
        <StatusTag :tone="installStatus(run).tone">{{ installStatus(run).text }}</StatusTag>
      </p>
    </div>
    <ul v-if="run.conflicts?.length" id="conflicts" class="conflicts" aria-label="버전 충돌">
      <li v-for="conflict in run.conflicts" :key="conflict.message"><SentenceLines :text="conflict.message" /></li>
    </ul>
    <StatusBar :segments="resultSegments(run)" large />
    <p v-if="headline"><SentenceLines :text="headline" /></p>
    <p v-if="unpinnedNote(run)" class="small muted">{{ unpinnedNote(run) }}</p>
    <p class="info-tags">
      <span v-if="environment" class="info-tag">{{ environment }}</span>
      <span v-if="run.files?.length > 1" class="info-tag">{{ run.files.map((file) => file.name).join(', ') }}</span>
      <span v-else-if="run.source_file?.format" class="info-tag">{{ run.source_file.format }}에서 읽음</span>
      <span class="info-tag">{{ formatTime(run.completed_at || run.created_at) }}</span>
    </p>
    <div class="links">
      <button class="btn" type="button" :disabled="rerunning" @click="analyseAgain">
        <span v-if="rerunning" class="spinner" aria-hidden="true" /><AppIcon v-else name="refresh" />{{ rerunning ? '분석하는 중' : '다시 분석' }}
      </button>
      <FileDownloads
        v-if="run.status !== 'failed'"
        :key="run.id"
        :project-id="run.project.id"
        :project-name="run.project.name"
        :run-id="run.id"
        :warning="changed ? '지난 분석으로 만든 파일입니다.' : ''"
      />
      <RouterLink v-if="run.previous_run" class="btn btn--text" :to="{ name: 'analysis-detail', params: { analysisId: run.previous_run } }">
        지난 분석 보기
      </RouterLink>
    </div>
    <TaskProgress
      :pending="rerunning"
      title="최신 파일을 분석하는 중"
      :steps="ANALYSIS_STEPS"
      :error="rerunError"
      @retry="analyseAgain"
    />
    <p v-if="storedAt" class="panel stored" role="status">
      <strong>일부는 최신 정보를 확인하지 못했습니다.</strong>
      OSV에 연결하지 못해 {{ formatTime(storedAt) }}에 확인해 둔 자료를 사용했습니다. 그 뒤에 나온 취약점은 빠졌을 수 있습니다.
    </p>
    <NextSteps v-if="!changed" :steps="resultSteps(run)" />
    <div v-if="hasUnpinned && !changed" id="pins">
      <PinAdvice :key="run.id" :run="run" />
    </div>

    <section v-if="run.items.length" class="group" aria-labelledby="confirmed-title">
      <h2 id="confirmed-title" class="group__title">결과</h2>
      <PlanComparison v-if="run.plans.length" :plans="run.plans" :items="run.items" :run="run" :readonly="Boolean(changed)" />
      <AnalysisItemList
        :items="run.items"
        :unpinned="run.unpinned"
        :transitive="run.transitive"
        :files="run.files"
        :show-lines="!run.source_file?.format"
        :unknown-help="hasAi ? 'AI 설명으로 확인할 일 보기' : ''"
      />
      <section v-if="run.source_file?.unread.length" id="unread" class="section stack" aria-labelledby="unread-title">
        <h3 id="unread-title" class="h2">파일에서 읽지 못한 항목</h3>
        <p v-if="unreadCount">패키지 {{ unreadCount }}개는 분석에 들어가지 않아 위 결과에 없습니다.</p>
        <UnreadItems :unread="run.source_file.unread" />
      </section>
    </section>

    <section v-if="isAnalysed && hasAi" id="ai" class="group group--ai" aria-labelledby="ai-title">
      <h2 id="ai-title" class="group__title"><AppIcon name="spark" :size="32" />AI 설명</h2>
      <AiExplanation :key="run.id" target="analysis" :target-id="run.id" />
    </section>
    <AnalysisComparison
      v-if="run.comparison"
      :comparison="run.comparison"
      :total="totalAdvisories"
      :transitive="transitiveTotal"
    />
  </div>
</template>

<style scoped>
/* 결과와 AI 추천을 제목과 바탕으로 나눈다. */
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

.result {
  display: flex;
  flex-wrap: wrap;
  gap: 12px 40px;
}

.result p {
  display: grid;
  justify-items: start;
  gap: 4px;
}

.conflicts {
  display: grid;
  gap: 4px;
  margin: 0;
  padding: 10px 14px;
  border-radius: var(--radius);
  background: var(--block-bg);
  list-style: none;
}

.stale {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 700;
  color: var(--review);
}

.links {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
</style>
