<script setup>
import { packageKey } from '../pickedPackages'
import { computed, nextTick, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { parseApiError } from '@/api/errors'
import { cancelPackageRequest, createPackageRequest, decidePackageRequest, listPackageRequests, reevaluatePackageRequest } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import AppPagination from '@/components/AppPagination.vue'
import AppSkeleton from '@/components/AppSkeleton.vue'
import { showToast } from '@/composables/useToast'
import { formatDateTime } from '../format'
import BulkApprove from './BulkApprove.vue'
import PickedRequests from './PickedRequests.vue'
import RequestDetail from './RequestDetail.vue'
import RequestForm from './RequestForm.vue'
import StatusBadge from './StatusBadge.vue'
import VerdictLabel from './VerdictLabel.vue'
import { findVerdict } from './verdicts'

const PAGE_SIZE = 10

const props = defineProps({
  projectId: { type: String, required: true },
  // 팀원 수에 따라 승인할 수 있는 요청이 달라진다.
  memberCount: { type: Number, required: true },
  // 판정한 뒤에 파일이나 환경이 바뀌었는지 알려 준다.
  project: { type: Object, required: true },
})
const emit = defineEmits(['approved', 'change', 'analyse'])

const route = useRoute()
const router = useRouter()
// 패키지 화면에서 ?request=이름으로 들어오면 양식을 열고 이름을 채운다. 제출은 사용자가 한다.
const packageName = computed(() =>
  typeof route.query.request === 'string' ? route.query.request.slice(0, 500) : '',
)
const REQUEST_HASH = /^#request-(\d+)$/
const requests = ref([])
const page = ref(1)
// 결정을 기다리는 것(열림)과 처리한 것(끝남)을 나눠 보여 준다.
const view = ref('open')
const openRequests = computed(() => requests.value.filter(({ status }) => status === 'pending'))
const closedRequests = computed(() => requests.value.filter(({ status }) => status !== 'pending'))
const sorted = computed(() => (view.value === 'open' ? openRequests.value : closedRequests.value))
const approvable = computed(() => openRequests.value.filter((item) => item.can_approve && item.verdict !== 'block'))
const totalPages = computed(() => Math.ceil(sorted.value.length / PAGE_SIZE))
const pageRequests = computed(() => sorted.value.slice((page.value - 1) * PAGE_SIZE, page.value * PAGE_SIZE))
const isLoading = ref(true)
const errorMessage = ref('')
const hasLoaded = ref(false)
// 승인으로 파일이 바뀌었으면 그 자리에서 다시 분석하도록 잇는다.
const isFileChanged = ref(false)
const isCreating = ref(Boolean(packageName.value))
const selectedId = ref(null)
let latestLoad = 0

async function load() {
  const current = ++latestLoad
  errorMessage.value = ''
  try {
    const { data } = await listPackageRequests(props.projectId)
    if (current === latestLoad) {
      requests.value = data
      hasLoaded.value = true
    }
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

// 새로고침했을 때 끝난 양식이 다시 열리지 않게 주소에서 이름을 지운다.
function closeForm() {
  isCreating.value = false
  if (route.query.request) router.replace({ query: {} })
}

function addRequest(request) {
  // 먼저 보낸 목록 요청의 응답이 새 요청을 지우지 않게 한다.
  latestLoad += 1
  isLoading.value = false
  requests.value = [request, ...requests.value]
  view.value = 'open'
  page.value = 1
  if (errorMessage.value) load()
}

// 새 요청의 첫 줄이 보이게 옮긴다.
function showRequest(id) {
  nextTick(() => document.getElementById(`request-${id}`)?.scrollIntoView())
}

function onCreated(request) {
  showToast('추가 요청을 올렸습니다.')
  addRequest(request)
  closeForm()
  selectedId.value = request.id
  showRequest(request.id)
}

async function decide(id, body) {
  try {
    const { data } = await decidePackageRequest(props.projectId, id, body)
    // 먼저 보낸 목록 요청의 응답이 처리 결과를 되돌리지 않게 한다.
    latestLoad += 1
    isLoading.value = false
    requests.value = requests.value.map((item) => (item.id === id ? data : item))
    showToast(data.status === 'approved' ? '요청을 승인했습니다.' : '요청을 거절했습니다.')
    if (selectedId.value === id) close()
    if (data.status === 'approved') {
      isFileChanged.value = true
      emit('approved')
      // 파일이 바뀌어 다른 대기 요청의 판정이 지난 것이 된다.
      load()
    }
  } catch (error) {
    // 다른 팀원이 먼저 처리했을 수 있으므로 최신 상태를 다시 불러온다.
    if (error.response?.status === 409) load()
    throw error
  }
}

async function reevaluate(id) {
  try {
    const { data } = await reevaluatePackageRequest(props.projectId, id)
    latestLoad += 1
    isLoading.value = false
    requests.value = requests.value.map((item) => (item.id === id ? data : item))
    showToast('다시 판정했습니다.')
  } catch (error) {
    if (error.response?.status === 409) load()
    throw error
  }
}

// 앞의 승인으로 파일이 바뀌므로 두 번째부터는 다시 판정해, 통과이거나 확인한 판정 그대로일 때만 승인한다.
async function approveAll(items) {
  let approved = 0
  const skipped = []
  for (const item of items) {
    try {
      if (approved || item.is_outdated) {
        const { data } = await reevaluatePackageRequest(props.projectId, item.id)
        if (data.verdict !== 'pass' && data.verdict !== item.verdict) {
          skipped.push(item.requirement)
          continue
        }
      }
      await decidePackageRequest(props.projectId, item.id, { status: 'approved', decision_note: '' })
      approved += 1
    } catch {
      skipped.push(item.requirement)
    }
  }
  if (approved) {
    isFileChanged.value = true
    emit('approved')
  }
  await load()
  showToast(skipped.length ? `${approved}개 승인. 남긴 요청: ${skipped.join(', ')}` : `${approved}개를 승인했습니다.`)
}

// AI가 추천한 버전으로 새 요청을 올려 판정한다. 통과 표시는 판정 결과로만 정한다.
async function useRecommendation(request, requirement) {
  const { data } = await createPackageRequest(props.projectId, { raw_text: requirement,
    // 앞 요청의 이유는 다른 패키지나 버전에 맞지 않을 수 있어 옮기지 않는다.
    purpose: packageKey(requirement) === packageKey(request.requirement)
      ? `${request.requirement} 대신 올리는 버전` : `${request.requirement} 대신 쓰는 패키지`,
  })
  addRequest(data)
  selectedId.value = data.id
  showRequest(data.id)
  showToast(data.verdict === 'pass' ? '추천 버전이 통과했습니다.' : '판정했습니다. 결과를 확인하세요.')
}

async function cancel(id) {
  try {
    const { data } = await cancelPackageRequest(props.projectId, id)
    latestLoad += 1
    isLoading.value = false
    requests.value = requests.value.map((item) => (item.id === id ? data : item))
    showToast('요청을 취소했습니다.')
    if (selectedId.value === id) close()
  } catch (error) {
    if (error.response?.status === 409) load()
    throw error
  }
}

// 대체 후보를 고르면 상세를 닫고 이름을 채운 양식을 연다.
async function requestAlternative(name) {
  selectedId.value = null
  isCreating.value = false
  await router.replace({ query: { request: name } })
  isCreating.value = true
  await nextTick()
  document.getElementById('requests')?.scrollIntoView()
}

function analyse() {
  isFileChanged.value = false
  emit('analyse')
}

function close() {
  selectedId.value = null
  if (REQUEST_HASH.test(route.hash)) router.replace({ query: route.query })
}

// 줄을 누르면 그 줄 아래를 펼치고, 다시 누르면 접는다.
function toggle(id) {
  if (selectedId.value === id) close()
  else selectedId.value = id
}

watch(() => props.memberCount, load, { immediate: true })
// 파일이나 팀 환경이 바뀌면 지난 판정인지가 달라진다.
watch(
  () => [props.project.latest_dependency_file?.id, props.project.python_version, props.project.platforms?.join()].join(),
  load,
)
// 다음에 할 일에서 #request-번호로 들어오면 그 요청을 연다.
watch(
  () => route.hash,
  (hash) => {
    const id = hash.match(REQUEST_HASH)?.[1]
    if (!id) return
    selectedId.value = Number(id)
    nextTick(() => document.getElementById(`request-${id}`)?.scrollIntoView())
  },
  { immediate: true },
)
watch([selectedId, () => requests.value.length], () => {
  const selected = requests.value.find((item) => item.id === selectedId.value)
  if (selected) view.value = selected.status === 'pending' ? 'open' : 'closed'
  const index = sorted.value.findIndex((item) => item.id === selectedId.value)
  if (index >= 0) page.value = Math.floor(index / PAGE_SIZE) + 1
})
// 프로젝트 요약에 같은 목록을 쓴다. 불러오는 중이면 undefined, 실패하면 null이다.
watch(
  () => (isLoading.value ? undefined : errorMessage.value ? null : requests.value),
  (value) => emit('change', value),
  { immediate: true },
)

</script>

<template>
  <section class="section stack">
    <h2 class="h2">요청 승인</h2>
    <p v-if="isFileChanged" class="changed" role="status">
      <AppIcon name="check" />승인한 내용이 의존성 파일에 반영되었습니다.
      <button class="btn btn--main" type="button" @click="analyse"><AppIcon name="search" />변경된 파일 분석하기</button>
    </p>
    <PickedRequests
      v-if="hasLoaded"
      :project-id="projectId"
      :requests="requests"
      @created="addRequest"
      @timeout="load"
    />
    <RequestForm
      v-if="isCreating"
      :project-id="projectId"
      :package-name="packageName"
      @created="onCreated"
      @timeout="load"
      @cancel="closeForm"
    />
    <div v-else class="actions">
      <button class="btn" type="button" @click="isCreating = true"><AppIcon name="plus" />패키지 추가 요청</button>
      <BulkApprove v-if="approvable.length" :requests="approvable" :approve="approveAll" />
    </div>

    <AppSkeleton v-if="isLoading" kind="rows" />
    <div v-else-if="errorMessage" class="state state--error stack" role="alert">
      <p>{{ errorMessage }}</p>
      <button class="btn" type="button" @click="retry">다시 시도</button>
    </div>
    <p v-else-if="!requests.length && !isCreating" class="muted">아직 추가 요청이 없습니다.</p>
    <div v-if="requests.length" class="tabs" role="group" aria-label="요청 보기">
      <button type="button" :aria-pressed="view === 'open'" @click="view = 'open'; page = 1">열림 {{ openRequests.length }}</button>
      <button type="button" :aria-pressed="view === 'closed'" @click="view = 'closed'; page = 1">끝남 {{ closedRequests.length }}</button>
    </div>
    <p v-if="requests.length && !sorted.length" class="muted">{{ view === 'open' ? '기다리는 요청이 없습니다.' : '처리한 요청이 없습니다.' }}</p>
    <table v-if="sorted.length && !isLoading && !errorMessage" class="table reqs">
      <thead>
        <tr>
          <th class="c1" scope="col">패키지</th>
          <th class="wide-only" scope="col">요청자</th>
          <th class="c4" scope="col">판정</th>
          <th class="c5" scope="col">상태</th>
        </tr>
      </thead>
      <tbody>
        <template v-for="request in pageRequests" :key="request.id">
        <!-- 줄 어디를 눌러도 여닫는다. 키보드로는 이름 버튼을 쓴다. -->
        <tr :id="`request-${request.id}`" class="row" :class="{ 'row--open': request.id === selectedId }" @click="toggle(request.id)">
          <td class="c1 name">
            <button class="open" type="button" :aria-expanded="request.id === selectedId">
              <AppIcon class="open__arrow" name="chevron-right" :size="18" />
              <span>{{ request.requirement }}</span>
            </button>
            <span class="narrow-only small muted requester">{{ request.requester?.username ?? '탈퇴한 사용자' }}</span>
          </td>
          <td class="wide-only">{{ request.requester?.username ?? '탈퇴한 사용자' }}</td>
          <td class="c4">
            <span class="tag" :class="`v-${findVerdict(request.verdict).value}`">
              <VerdictLabel :value="request.verdict" />
            </span>
          </td>
          <td class="c5">
            <StatusBadge :status="request.status" />
            <span class="small muted when">{{ formatDateTime(request.decided_at ?? request.created_at) }}</span>
          </td>
        </tr>
        <tr v-if="request.id === selectedId" class="opened">
          <td colspan="4">
            <RequestDetail
              :request="request"
              :project="project"
              :decide="decide"
              :reevaluate="reevaluate"
              :cancel="cancel"
              :use-recommendation="useRecommendation"
              @request="requestAlternative"
            />
          </td>
        </tr>
        </template>
      </tbody>
    </table>
    <AppPagination v-model:page="page" :total-pages="totalPages" label="추가 요청 페이지" />

  </section>
</template>

<style scoped>
.row {
  cursor: pointer;
  scroll-margin-top: calc(var(--topbar) + 8px);
}

.row:hover > td,
.row--open > td {
  background: var(--brand-tint);
}

.opened > td {
  padding: 16px 16px 24px;
  border-left: 3px solid var(--brand);
}

.requester {
  padding-left: 22px;
}

.when {
  display: block;
}

@media (max-width: 767px) {
  .requester {
    display: block;
  }
}

.row--open .open__arrow {
  transform: rotate(90deg);
}

/* 패키지 이름은 누르기 쉽게 칸이 높아서 같은 줄의 글자와 가운데를 맞춘다. */
.reqs tbody td {
  vertical-align: middle;
}

.changed {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 12px;
  font-weight: 700;
}

/* 좁은 화면에서는 배지가 칸을 넘지 않게 아이콘을 뺀다. */
@media (max-width: 767px) {
  .c5 :deep(.status) {
    padding: 2px 6px;
  }

  .c5 :deep(.app-icon) {
    display: none;
  }
}

.open {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  max-width: 100%;
  min-height: 44px;
  padding: 0;
  border: 0;
  background: none;
  color: inherit;
  font: inherit;
  text-align: left;
  overflow-wrap: anywhere;
  cursor: pointer;
}

.open:hover {
  color: var(--brand);
}

.open .app-icon {
  flex: none;
  color: var(--ink-2);
}
</style>
