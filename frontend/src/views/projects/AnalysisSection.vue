<script setup>
import { computed, ref } from 'vue'
import { isTimeout, parseApiError } from '@/api/errors'
import { listAnalyses, runAnalysis } from '@/api/projects'
import AppPagination from '@/components/AppPagination.vue'
import ErrorText from '@/components/ErrorText.vue'
import { useSubmit } from '@/composables/useSubmit'
import { RUN_STATUS, runErrorMessage } from '@/views/analysis/labels'
import { formatDateTime } from './format'

const PAGE_SIZE = 5

const props = defineProps({
  projectId: { type: String, required: true },
  latestFileId: { type: Number, default: null },
})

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
      '응답이 늦어지고 있습니다. 서버에서 분석이 끝났을 수 있어 목록을 다시 불러왔습니다. 결과가 없으면 잠시 후 새로고침하세요.'
  }
  page.value = 1
  await load()
})

function summarize({ status, error_code: errorCode, summary }) {
  if (status === 'failed') return runErrorMessage(errorCode)
  const unconfirmed = summary.unknown + summary.not_evaluated
  return [
    `패키지 ${summary.items}개`,
    `취약점 발견 ${summary.affected}개`,
    ...(unconfirmed ? [`미확인 ${unconfirmed}개`] : []),
  ].join(' · ')
}

load()
</script>

<template>
  <section class="section stack">
    <h2 class="h2">취약점 분석</h2>
    <p class="small muted">의존성 파일의 패키지에 알려진 보안 결함이 있는지 찾고, 바꿀 버전을 제안합니다.</p>
    <p v-if="!latestFileId" class="state">의존성 파일을 올리면 분석할 수 있습니다.</p>
    <template v-else>
      <p v-if="isOutdated">최신 의존성 파일은 아직 분석하지 않았습니다.</p>
      <div class="actions">
        <button class="btn btn--main" type="button" :disabled="isPending" @click="submit()">
          {{ isPending ? '분석 중…' : '분석 실행' }}
        </button>
      </div>
      <p v-if="isPending" class="small muted" role="status">
        최신 의존성 파일을 분석하고 있습니다. 30초 넘게 걸릴 수 있습니다.
      </p>
      <p v-else-if="notice" role="status">{{ notice }}</p>
      <ErrorText v-if="message">{{ fields.dependency_file?.join(' ') || message }}</ErrorText>
    </template>

    <p v-if="isLoading" class="state" role="status">분석 결과를 불러오는 중…</p>
    <div v-else-if="errorMessage" class="state state--error stack" role="alert">
      <p>{{ errorMessage }}</p>
      <button class="btn" type="button" @click="retry">다시 시도</button>
    </div>
    <template v-else-if="runs.length">
      <h3>분석 결과 {{ runs.length }}개</h3>
      <ul>
        <li v-for="run in pageRuns" :key="run.id" class="reason">
          <RouterLink :to="{ name: 'analysis-detail', params: { analysisId: run.id } }">
            {{ formatDateTime(run.created_at) }} 결과 보기
          </RouterLink>
          <span>{{ RUN_STATUS[run.status]?.text ?? run.status }} · {{ summarize(run) }}</span>
        </li>
      </ul>
      <AppPagination v-model:page="page" :total-pages="totalPages" label="분석 결과 페이지" />
    </template>
    <p v-else-if="latestFileId" class="state">아직 분석한 결과가 없습니다.</p>
  </section>
</template>
