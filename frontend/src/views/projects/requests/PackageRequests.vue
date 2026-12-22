<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { parseApiError } from '@/api/errors'
import { decidePackageRequest, listPackageRequests } from '@/api/projects'
import RequestDetail from './RequestDetail.vue'
import RequestForm from './RequestForm.vue'
import VerdictLabel from './VerdictLabel.vue'
import { findVerdict, STATUS_LABELS } from './verdicts'

const props = defineProps({
  projectId: { type: String, required: true },
  // 팀원 수에 따라 승인할 수 있는 요청이 달라진다.
  memberCount: { type: Number, required: true },
})
const emit = defineEmits(['approved'])

const requests = ref([])
const isLoading = ref(true)
const errorMessage = ref('')
const isCreating = ref(false)
const selectedId = ref(null)
const list = ref(null)
const selected = computed(() => requests.value.find(({ id }) => id === selectedId.value))
let latestLoad = 0

async function load() {
  const current = ++latestLoad
  errorMessage.value = ''
  try {
    const { data } = await listPackageRequests(props.projectId)
    if (current === latestLoad) requests.value = data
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

function onCreated(request) {
  // 먼저 보낸 목록 요청의 응답이 새 요청을 지우지 않게 한다.
  latestLoad += 1
  isLoading.value = false
  requests.value = [request, ...requests.value]
  isCreating.value = false
  selectedId.value = request.id
  if (errorMessage.value) load()
}

async function decide(id, body) {
  try {
    const { data } = await decidePackageRequest(props.projectId, id, body)
    // 먼저 보낸 목록 요청의 응답이 처리 결과를 되돌리지 않게 한다.
    latestLoad += 1
    isLoading.value = false
    requests.value = requests.value.map((item) => (item.id === id ? data : item))
    if (data.status === 'approved') emit('approved')
  } catch (error) {
    // 다른 팀원이 먼저 처리했을 수 있으므로 최신 상태를 다시 불러온다.
    if (error.response?.status === 409) load()
    throw error
  }
}

async function close() {
  const id = selectedId.value
  selectedId.value = null
  await nextTick()
  list.value?.querySelector(`[data-request="${id}"]`)?.focus()
}

watch(() => props.memberCount, load, { immediate: true })
</script>

<template>
  <section class="section stack">
    <h2 class="h2">패키지 추가 요청</h2>
    <RequestForm
      v-if="isCreating"
      :project-id="projectId"
      @created="onCreated"
      @timeout="load"
      @cancel="isCreating = false"
    />
    <div v-else class="actions">
      <button class="btn btn--main" type="button" @click="isCreating = true">추가 요청하기</button>
    </div>

    <p v-if="isLoading" class="state" role="status">추가 요청을 불러오는 중…</p>
    <div v-else-if="errorMessage" class="state state--error stack" role="alert">
      <p>{{ errorMessage }}</p>
      <button class="btn" type="button" @click="retry">다시 시도</button>
    </div>
    <p v-else-if="!requests.length" class="state">
      아직 추가 요청이 없습니다. AI가 추천한 패키지를 설치하기 전에 올려 보세요.
    </p>
    <table v-else ref="list" class="table reqs">
      <thead>
        <tr>
          <th class="c1" scope="col">패키지</th>
          <th class="wide-only" scope="col">요청자</th>
          <th class="c4" scope="col">판정</th>
          <th class="c5" scope="col">상태</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="request in requests" :key="request.id">
          <td class="c1 name">
            <button
              class="open"
              type="button"
              :data-request="request.id"
              :aria-expanded="request.id === selectedId"
              @click="selectedId = request.id"
            >
              {{ request.requirement }}
            </button>
            <span class="narrow-only small muted">{{ request.requester?.username ?? '탈퇴한 사용자' }}</span>
          </td>
          <td class="wide-only">{{ request.requester?.username ?? '탈퇴한 사용자' }}</td>
          <td class="c4">
            <span class="tag" :class="`v-${findVerdict(request.verdict).value}`">
              <VerdictLabel :value="request.verdict" />
            </span>
          </td>
          <td class="c5">{{ STATUS_LABELS[request.status] }}</td>
        </tr>
      </tbody>
    </table>

    <RequestDetail
      v-if="selected"
      :key="selected.id"
      :request="selected"
      :decide="decide"
      @close="close"
    />
  </section>
</template>

<style scoped>
.open {
  display: block;
  max-width: 100%;
  min-height: 44px;
  padding: 0;
  border: 0;
  background: none;
  color: inherit;
  font: inherit;
  text-align: left;
  text-decoration: underline;
  text-underline-offset: 4px;
  overflow-wrap: anywhere;
  cursor: pointer;
}
</style>
