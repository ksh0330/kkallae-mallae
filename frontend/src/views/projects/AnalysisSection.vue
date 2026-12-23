<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { isTimeout, parseApiError } from '@/api/errors'
import { listAnalyses, runAnalysis } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import AppPagination from '@/components/AppPagination.vue'
import AppSkeleton from '@/components/AppSkeleton.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import TaskProgress from '@/components/TaskProgress.vue'
import { useSubmit } from '@/composables/useSubmit'
import { ANALYSIS_STEPS, listStatus, runErrorMessage } from '@/views/analysis/labels'
import StatusTag from '@/views/packages/StatusTag.vue'
import { formatDateTime } from './format'
import { isSameEnvironment, runSegments } from './nextSteps'
import { clearRunning, isFinished, markRunning, RUNNING_WAIT, runningSince } from './running'
import StatusBar from './StatusBar.vue'

const PAGE_SIZE = 5

const props = defineProps({
  projectId: { type: String, required: true },
  latestFile: { type: Object, default: null },
  // 지금의 Python 버전과 운영체제
  project: { type: Object, required: true },
})
const emit = defineEmits(['change', 'running'])
const latestFileId = computed(() => props.latestFile?.id)

const router = useRouter()
let isGone = false
let timer
// 새로고침하기 전에 시작한 분석을 기다리는 중
const isResuming = ref(false)
onBeforeUnmount(() => {
  isGone = true
  clearTimeout(timer)
})

const runs = ref([])
const isLoading = ref(true)
const errorMessage = ref('')
const notice = ref('')
const page = ref(1)
// 가장 최근 결과만 펼쳐 보여주고 지난 결과는 접어 둔다.
const pastRuns = computed(() => runs.value.slice(1))
const totalPages = computed(() => Math.ceil(pastRuns.value.length / PAGE_SIZE))
const pageRuns = computed(() => pastRuns.value.slice((page.value - 1) * PAGE_SIZE, page.value * PAGE_SIZE))
const isFileChanged = computed(
  () => runs.value.length > 0 && latestFileId.value && runs.value[0].dependency_file !== latestFileId.value,
)
const isOutdated = computed(
  () => isFileChanged.value || (runs.value.length > 0 && (
    // 함께 분석하는 파일에서 하나를 빼도 다시 분석해야 한다.
    props.project.analysis_state?.status === 'not_analysed' || !isSameEnvironment(props.project, runs.value[0]))),
)
let latestLoad = 0

async function load() {
  const current = ++latestLoad
  errorMessage.value = ''
  try {
    const { data } = await listAnalyses(props.projectId)
    if (current === latestLoad) runs.value = data
  } catch (error) {
    if (current === latestLoad) errorMessage.value = parseApiError(error).message
  } finally {
    if (current === latestLoad) isLoading.value = false
  }
}

// 끝났는지 목록을 몇 초마다 다시 본다.
function resume(since) {
  if (isFinished(runs.value, since) || Date.now() - since > RUNNING_WAIT) {
    isResuming.value = false
    clearRunning(props.projectId)
    return
  }
  isResuming.value = true
  timer = setTimeout(async () => {
    await load()
    if (!isGone) resume(since)
  }, 3000)
}

function retry() {
  isLoading.value = true
  load()
}

const { isPending, message, fields, submit } = useSubmit(async () => {
  notice.value = ''
  markRunning(props.projectId)
  try {
    const { data } = await runAnalysis(props.projectId)
    clearRunning(props.projectId)
    // 기다리는 동안 다른 화면으로 옮겼으면 끌고 오지 않는다.
    if (!isGone) await router.push({ name: 'analysis-detail', params: { analysisId: data.id } })
    return
  } catch (error) {
    if (!isTimeout(error)) {
      // 화면을 벗어나 요청이 끊긴 것이면 기억을 남겨 돌아왔을 때 이어 받는다.
      if (error.response) clearRunning(props.projectId)
      throw error
    }
    notice.value =
      '응답이 늦어 목록을 다시 불러왔습니다. 결과가 아직 없으면 잠시 후 새로고침하세요.'
  }
  page.value = 1
  await load()
})

// 프로젝트 요약에 같은 목록을 쓴다. 불러오는 중이면 undefined, 실패하면 null이다.
watch(
  () => (isLoading.value ? undefined : errorMessage.value ? null : runs.value),
  (value) => emit('change', value),
  { immediate: true },
)

load().then(() => {
  const since = runningSince(props.projectId)
  if (since && !isGone) resume(since)
})

const isRunning = computed(() => isPending.value || isResuming.value)
watch(isRunning, (value) => emit('running', value), { immediate: true })

defineExpose({ run: () => !isRunning.value && submit() })
</script>

<template>
  <section class="section stack">
    <h2 class="h2">취약점 분석</h2>
    <p v-if="!latestFileId" class="muted">의존성 파일을 올리면 분석할 수 있습니다.</p>
    <template v-else>
      <TaskProgress
        :pending="isRunning"
        title="최신 파일을 분석하는 중"
        :steps="ANALYSIS_STEPS"
        :error="fields.dependency_file?.join(' ') || (message && `의존성 파일은 저장되었지만 분석에 실패했습니다. ${message}`)"
        :retryable="!fields.dependency_file"
        @retry="submit()"
      />
      <p v-if="notice && !isPending" role="status"><SentenceLines :text="notice" /></p>
    </template>

    <div v-if="latestFileId && !isLoading && !errorMessage && !runs.length && !isRunning" class="actions">
      <button class="btn btn--main" type="button" @click="submit()"><AppIcon name="search" />분석 시작</button>
    </div>

    <AppSkeleton v-if="isLoading" kind="rows" />
    <div v-else-if="errorMessage" class="state state--error stack" role="alert">
      <p>{{ errorMessage }}</p>
      <button class="btn" type="button" @click="retry">다시 시도</button>
    </div>
    <template v-else-if="runs.length">
      <div class="latest stack">
        <p v-if="runs[0].status === 'failed'">{{ runErrorMessage(runs[0].error_code) }}</p>
        <StatusBar v-else :segments="runSegments(runs[0].summary, isFileChanged ? null : latestFile)" large />
        <p class="small muted">{{ formatDateTime(runs[0].created_at) }} 분석<template v-if="isOutdated">. 분석 후 {{ isFileChanged ? '파일이' : '팀 환경이' }} 변경되었습니다.</template></p>
        <div class="actions">
          <RouterLink
            class="btn"
            :to="{ name: 'analysis-detail', params: { analysisId: runs[0].id } }"
          >
            {{ runs[0].status === 'failed' ? '이유 보기' : '결과 보기' }}
          </RouterLink>
          <!-- 파일이나 환경이 그대로면 같은 결과라 다시 분석하지 않는다. -->
          <button v-if="isOutdated || runs[0].status === 'failed'" class="btn btn--main" type="button" :disabled="isRunning" @click="submit()">
            <span v-if="isPending" class="spinner" aria-hidden="true" /><AppIcon v-else name="refresh" />{{ isPending ? '분석하는 중' : '다시 분석' }}
          </button>
        </div>
      </div>
      <details v-if="pastRuns.length" class="more">
        <summary>지난 분석 기록 {{ pastRuns.length }}개</summary>
        <ul>
          <li v-for="run in pageRuns" :key="run.id" class="reason">
            <p class="run">
              <RouterLink :to="{ name: 'analysis-detail', params: { analysisId: run.id } }">
                {{ formatDateTime(run.created_at) }} 결과 보기
              </RouterLink>
              <StatusTag :tone="listStatus(run).tone">{{ listStatus(run).text }}</StatusTag>
            </p>
          </li>
        </ul>
        <AppPagination v-model:page="page" :total-pages="totalPages" label="지난 분석 페이지" />
      </details>
    </template>
  </section>
</template>

<style scoped>
.run {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 12px;
}
</style>
