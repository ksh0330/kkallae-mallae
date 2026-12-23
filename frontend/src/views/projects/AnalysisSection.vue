<script setup>
import { computed, ref, watch } from 'vue'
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
import { runSegments } from './nextSteps'
import StatusBar from './StatusBar.vue'

const PAGE_SIZE = 5

const props = defineProps({
  projectId: { type: String, required: true },
  latestFileId: { type: Number, default: null },
})
const emit = defineEmits(['change'])

const runs = ref([])
const isLoading = ref(true)
const errorMessage = ref('')
const notice = ref('')
const page = ref(1)
const totalPages = computed(() => Math.ceil(runs.value.length / PAGE_SIZE))
const pageRuns = computed(() => runs.value.slice((page.value - 1) * PAGE_SIZE, page.value * PAGE_SIZE))
const isOutdated = computed(
  () => runs.value.length > 0 && props.latestFileId && runs.value[0].dependency_file !== props.latestFileId,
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

function retry() {
  isLoading.value = true
  load()
}

const { isPending, message, fields, submit } = useSubmit(async () => {
  notice.value = ''
  try {
    const { data } = await runAnalysis(props.projectId)
    notice.value =
      data.status === 'failed'
        ? '분석하지 못했습니다. 아래에서 이유를 확인하세요.'
        : '분석이 끝났습니다. 아래에서 결과를 확인하세요.'
  } catch (error) {
    if (!isTimeout(error)) throw error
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

load()
</script>

<template>
  <section class="section stack">
    <h2 class="h2">취약점 분석</h2>
    <p class="small muted">알려진 보안 결함이 있는 패키지를 찾고, 바꿀 버전을 제안합니다.</p>
    <p v-if="!latestFileId" class="state">의존성 파일을 올리면 분석할 수 있습니다.</p>
    <template v-else>
      <p v-if="isOutdated" class="info-tags">
        <span class="info-tag"><AppIcon name="info" :size="16" />최신 의존성 파일은 아직 분석하지 않음</span>
      </p>
      <div class="actions">
        <button class="btn btn--main" type="button" :disabled="isPending" @click="submit()">
          <span v-if="isPending" class="spinner" aria-hidden="true" /><AppIcon v-else name="search" />{{ isPending ? '분석하는 중' : '분석 실행' }}
        </button>
      </div>
      <TaskProgress
        :pending="isPending"
        title="최신 파일을 분석하는 중"
        :steps="ANALYSIS_STEPS"
        :error="fields.dependency_file?.join(' ') || message"
        :retryable="!fields.dependency_file"
        @retry="submit()"
      />
      <p v-if="notice && !isPending" role="status"><SentenceLines :text="notice" /></p>
    </template>

    <AppSkeleton v-if="isLoading" kind="rows" />
    <div v-else-if="errorMessage" class="state state--error stack" role="alert">
      <p>{{ errorMessage }}</p>
      <button class="btn" type="button" @click="retry">다시 시도</button>
    </div>
    <template v-else-if="runs.length">
      <h3>분석 결과 {{ runs.length }}개</h3>
      <ul>
        <li v-for="run in pageRuns" :key="run.id" class="reason">
          <p class="run">
            <RouterLink :to="{ name: 'analysis-detail', params: { analysisId: run.id } }">
              {{ formatDateTime(run.created_at) }} 결과 보기
            </RouterLink>
            <StatusTag :tone="listStatus(run).tone">{{ listStatus(run).text }}</StatusTag>
          </p>
          <p v-if="run.status === 'failed'" class="small">{{ runErrorMessage(run.error_code) }}</p>
          <template v-else>
            <p class="small muted">패키지 {{ run.summary.items }}개</p>
            <StatusBar :segments="runSegments(run.summary)" />
          </template>
        </li>
      </ul>
      <AppPagination v-model:page="page" :total-pages="totalPages" label="분석 결과 페이지" />
    </template>
    <p v-else-if="latestFileId" class="state">아직 분석한 결과가 없습니다.</p>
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
