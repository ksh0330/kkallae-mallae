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
import { runSegments } from './nextSteps'
import StatusBar from './StatusBar.vue'

const PAGE_SIZE = 5

const props = defineProps({
  projectId: { type: String, required: true },
  latestFile: { type: Object, default: null },
})
const emit = defineEmits(['change'])
const latestFileId = computed(() => props.latestFile?.id)

const router = useRouter()
let isGone = false
onBeforeUnmount(() => (isGone = true))

const runs = ref([])
const isLoading = ref(true)
const errorMessage = ref('')
const notice = ref('')
const page = ref(1)
// 가장 최근 결과만 펼쳐 보여주고 지난 결과는 접어 둔다.
const pastRuns = computed(() => runs.value.slice(1))
const totalPages = computed(() => Math.ceil(pastRuns.value.length / PAGE_SIZE))
const pageRuns = computed(() => pastRuns.value.slice((page.value - 1) * PAGE_SIZE, page.value * PAGE_SIZE))
const isOutdated = computed(
  () => runs.value.length > 0 && latestFileId.value && runs.value[0].dependency_file !== latestFileId.value,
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
    // 기다리는 동안 다른 화면으로 옮겼으면 끌고 오지 않는다.
    if (!isGone) await router.push({ name: 'analysis-detail', params: { analysisId: data.id } })
    return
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

defineExpose({ run: () => !isPending.value && submit() })
</script>

<template>
  <section class="section stack">
    <h2 class="h2">취약점 분석</h2>
    <p v-if="!latestFileId" class="muted">의존성 파일을 올리면 분석할 수 있습니다.</p>
    <template v-else>
      <div v-if="!isLoading && (!runs.length || isOutdated)" class="actions">
        <button class="btn btn--main" type="button" :disabled="isPending" @click="submit()">
          <span v-if="isPending" class="spinner" aria-hidden="true" /><AppIcon v-else name="search" />{{ isPending ? '분석하는 중' : '분석 실행' }}
        </button>
      </div>
      <TaskProgress
        :pending="isPending"
        title="최신 파일을 분석하는 중"
        :steps="ANALYSIS_STEPS"
        :error="fields.dependency_file?.join(' ') || (message && `의존성 파일은 저장돼 있습니다. 분석만 실패했습니다. ${message}`)"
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
      <div class="latest stack">
        <p v-if="runs[0].status === 'failed'">{{ runErrorMessage(runs[0].error_code) }}</p>
        <StatusBar v-else :segments="runSegments(runs[0].summary, isOutdated ? null : latestFile)" large />
        <p class="small muted">{{ formatDateTime(runs[0].created_at) }} 분석<template v-if="isOutdated"> · 그 뒤에 파일이 바뀜</template></p>
        <div class="actions">
          <RouterLink
            class="btn"
            :to="{ name: 'analysis-detail', params: { analysisId: runs[0].id } }"
          >
            {{ runs[0].status === 'failed' ? '이유 보기' : '결과와 대응 방법 보기' }}
          </RouterLink>
          <button v-if="!isOutdated" class="btn" type="button" :disabled="isPending" @click="submit()">
            <span v-if="isPending" class="spinner" aria-hidden="true" /><AppIcon v-else name="refresh" />{{ isPending ? '분석하는 중' : '다시 분석' }}
          </button>
        </div>
      </div>
      <details v-if="pastRuns.length" class="more">
        <summary>지난 분석 {{ pastRuns.length }}개 보기</summary>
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
