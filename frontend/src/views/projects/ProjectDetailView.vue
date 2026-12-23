<script setup>
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router'
import { parseApiError } from '@/api/errors'
import { getAnalysis, getProject, listMembers, updateProject } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import AppSkeleton from '@/components/AppSkeleton.vue'
import BackLink from '@/components/BackLink.vue'
import { showToast } from '@/composables/useToast'
import AnalysisSection from './AnalysisSection.vue'
import DependencyFileSection from './DependencyFileSection.vue'
import FileDownloads from './FileDownloads.vue'
import { formatDateTime } from './format'
import { findCurrentRun, findNextSteps, findStages, waitingRequests } from './nextSteps'
import NextSteps from './NextSteps.vue'
import { platformLabels } from './platforms'
import ProjectDelete from './ProjectDelete.vue'
import ProjectForm from './ProjectForm.vue'
import ProjectMembers from './ProjectMembers.vue'
import ProjectOutline from './ProjectOutline.vue'
import PackageRequests from './requests/PackageRequests.vue'

const props = defineProps({
  projectId: {
    type: String,
    required: true,
  },
})

const route = useRoute()
const router = useRouter()
const project = ref(null)
const members = ref([])
const isLoading = ref(true)
const errorMessage = ref('')
const isMissing = ref(false)
const isEditing = ref(false)
const requests = ref()
const runs = ref()
const analysisSection = useTemplateRef('analysisSection')
const isAnalysing = ref(false)
const isOwner = computed(() => project.value?.role === 'owner')

// 버전 충돌, 취약한 패키지 이름, 바꿀 버전은 분석 상세에만 있다.
const analysis = ref(null)
const reportRunId = computed(() => {
  const run = project.value && findCurrentRun(project.value, runs.value)
  return run && run.status !== 'failed' ? run.id : null
})
// 요청과 분석을 모두 확인한 뒤에 보여준다. 하나씩 나타나 순서가 바뀌지 않게 한다.
const isReady = computed(() => requests.value !== undefined && runs.value !== undefined)
const nextSteps = computed(() =>
  project.value && isReady.value
    ? findNextSteps({ project: project.value, requests: requests.value, runs: runs.value, analysis: analysis.value })
      // 분석하는 동안에는 분석하라고 하지 않는다.
      .filter(({ kind }) => !(isAnalysing.value && kind === 'analyse'))
    : [],
)
const stages = computed(() =>
  findStages({ project: project.value, runs: runs.value, steps: nextSteps.value }),
)

// 단계마다 한 화면씩 보여 준다. 주소의 #단계, 없으면 마지막에 보던 단계를 연다.
const GUIDES = {
  files: '분석할 의존성 파일을 준비합니다. 패키지를 골라 새로 만들거나 기존 파일을 올릴 수 있습니다.',
  analysis: '현재 파일의 패키지에 알려진 취약점이나 버전 충돌이 있는지 확인합니다.',
  todo: '변경할 버전은 분석 결과에서 선택해 적용할 수 있습니다.',
  requests: '패키지를 추가하려면 요청을 올려 주세요. 판정 후 승인하면 파일에 반영됩니다.',
  downloads: '선택한 버전이 반영된 파일을 내려받아 프로젝트에 넣으세요.',
  settings: '프로젝트 정보와 팀원을 관리합니다.',
}
const seenKey = () => `kkallae_seen_${props.projectId}`
function readSeen() {
  try {
    return JSON.parse(sessionStorage.getItem(seenKey())) ?? {}
  } catch {
    return {}
  }
}
const chosen = ref('files')
const hashStep = computed(() => {
  if (route.query.request || route.hash.startsWith('#request-')) return 'requests'
  const id = route.hash.slice(1)
  return Object.hasOwn(GUIDES, id) ? id : ''
})
const step = computed(() => hashStep.value || chosen.value)
// 내용의 첫 줄이 화면 위로 밀려나 있을 때만 그곳으로 옮긴다. 보이면 움직이지 않는다.
const main = useTemplateRef('main')
async function showTop() {
  await nextTick()
  const element = main.value
  if (element && element.getBoundingClientRect().top < parseFloat(getComputedStyle(element).scrollMarginTop)) {
    element.scrollIntoView()
  }
}
watch(step, showTop)
function onApproved() {
  refreshLatestFile()
  showTop()
}
// 단계를 바꿀 때 화면이 움직이지 않게 주소의 #를 지우고 여기서 기억한다.
function go(id) {
  chosen.value = id
  if (route.hash || route.query.request) router.replace({ query: {} })
}

// 목차는 순서대로 하는 일만 담는다. 설정은 위의 설정 버튼으로 연다.
const outline = computed(() => {
  const [file, analyse, respond] = stages.value
  const waiting = waitingRequests(requests.value).length
  const state = (stage) => ({ done: stage.isDone, isCurrent: stage.isCurrent, note: stage.isCurrent ? '할 일' : '' })
  return [
    { id: 'files', title: '의존성 파일', short: '파일', ...state(file) },
    { id: 'analysis', title: '취약점과 충돌 분석', short: '분석', ...state(analyse) },
    { id: 'todo', title: '취약점 대응', short: '대응', ...state(respond), remaining: respond.remaining },
    {
      id: 'requests', title: '패키지 추가와 승인', short: '승인',
      done: Boolean(requests.value?.length) && !waiting, note: waiting ? `대기 ${waiting}` : '',
    },
    // 파일 받기는 순서와 상관없이 언제든 할 수 있다.
    ...(project.value.latest_dependency_file ? [{ id: 'downloads', title: '파일 받기', short: '받기', extra: true }] : []),
  ]
})
const sequence = computed(() => outline.value.filter(({ extra }) => !extra))
const position = computed(() => sequence.value.findIndex(({ id }) => id === step.value))
const previousItem = computed(() => (position.value > 0 ? sequence.value[position.value - 1] : null))
const nextItem = computed(() => (position.value < 0 ? null : sequence.value[position.value + 1]))
const todoSteps = computed(() =>
  nextSteps.value.filter(({ kind }) => ['conflict', 'vulnerable', 'unpinned', 'unconfirmed', 'failed'].includes(kind)),
)

// 앞 단계를 끝낸 자리에서 바로 분석을 시작하고, 진행 상황이 보이는 단계로 옮긴다.
async function analyse() {
  go('analysis')
  await nextTick()
  analysisSection.value.run()
}

watch(reportRunId, async (id) => {
  analysis.value = null
  if (!id) return
  try {
    const { data } = await getAnalysis(id)
    if (id === reportRunId.value) analysis.value = data
  } catch {
    // 상세를 못 읽으면 요약으로 아는 것만 보여준다.
  }
})

// 처음 다 불러오면 볼 단계를 정하고, 결과 화면에서 돌아왔으면 보던 위치로 옮긴다.
watch(isReady, async (ready) => {
  if (!ready) return
  const seen = readSeen()
  const current = outline.value.find(({ isCurrent }) => isCurrent)?.id
  // 설정 화면은 되살리지 않는다. 남은 단계가 없으면 분석 결과로 가는 대응 화면을 연다.
  const rest = waitingRequests(requests.value).length ? 'requests' : reportRunId.value ? 'todo' : 'files'
  chosen.value = (seen.step !== 'settings' && seen.step) || current || rest
  const { back, forward } = window.history.state ?? {}
  const returned = Boolean(forward) || String(back ?? '').startsWith('/analyses/')
  await nextTick()
  if (returned && seen.y) window.scrollTo(0, seen.y)
})

onBeforeRouteLeave(() => {
  if (!isReady.value) return
  try {
    sessionStorage.setItem(seenKey(), JSON.stringify({ step: step.value, y: window.scrollY }))
  } catch {
    // 저장소를 쓸 수 없으면 처음 단계를 연다.
  }
})

let latestLoad = 0

async function load() {
  const id = props.projectId
  const current = ++latestLoad
  isLoading.value = true
  isMissing.value = false
  isEditing.value = false
  errorMessage.value = ''
  project.value = null
  requests.value = undefined
  runs.value = undefined
  try {
    const [projectResponse, memberResponse] = await Promise.all([getProject(id), listMembers(id)])
    if (current !== latestLoad) return
    project.value = projectResponse.data
    members.value = memberResponse.data
  } catch (error) {
    if (current !== latestLoad) return
    const parsed = parseApiError(error)
    isMissing.value = parsed.status === 404
    errorMessage.value = isMissing.value
      ? '프로젝트가 없거나 볼 수 있는 권한이 없습니다.'
      : parsed.message
  } finally {
    if (current === latestLoad) isLoading.value = false
  }
}

async function save(values) {
  const current = latestLoad
  const { data } = await updateProject(props.projectId, values)
  showToast('저장했습니다.')
  // 응답 전에 다른 프로젝트로 이동했으면 그 화면을 덮어쓰지 않는다.
  if (current !== latestLoad) return
  project.value = data
  isEditing.value = false
  await nextTick()
  window.scrollTo(0, 0)
}

function onUploaded(file) {
  project.value.latest_dependency_file = file
  refreshLatestFile()
}

// 승인으로 생긴 새 의존성 파일을 보여준다. 실패해도 승인 결과는 이미 화면에 있다.
async function refreshLatestFile() {
  const current = latestLoad
  try {
    const { data } = await getProject(props.projectId)
    if (current === latestLoad && project.value) {
      project.value.latest_dependency_file = data.latest_dependency_file
      project.value.dependency_files = data.dependency_files
      project.value.analysis_state = data.analysis_state
    }
  } catch {
    // 다음에 화면을 열 때 다시 불러온다.
  }
}

watch(() => props.projectId, load, { immediate: true })
</script>

<template>
  <section class="stack">
    <BackLink :to="{ name: 'project-list' }">프로젝트 목록</BackLink>

    <AppSkeleton v-if="isLoading" kind="project" />
    <div v-else-if="errorMessage" class="state state--error stack" role="alert">
      <p>{{ errorMessage }}</p>
      <button v-if="!isMissing" class="btn" type="button" @click="load">다시 시도</button>
    </div>

    <template v-else>
      <header class="head">
        <div class="head__title">
          <h1 class="h1 wrap"><AppIcon class="head__icon" :name="project.icon" :size="32" />{{ project.name }}</h1>
          <button class="btn btn--small btn--text" type="button" :aria-pressed="step === 'settings'" @click="go('settings')">
            <AppIcon name="edit" :size="16" />설정
          </button>
        </div>
        <p v-if="project.description" class="wrap description">{{ project.description }}</p>
        <div class="info-tags environment">
          <span class="info-tag">Python {{ project.python_version }}</span>
          <span class="info-tag">{{ platformLabels(project.platforms) }}</span>
          <span class="info-tag">팀원 {{ members.length }}명</span>
        </div>
      </header>

      <NextSteps v-if="nextSteps.length" :steps="nextSteps" can-analyse @analyse="analyse" />

      <div class="layout">
      <!-- 요청과 분석을 다 불러온 뒤 한 번에 보여줘 아래 내용이 여러 번 밀리지 않게 한다. -->
      <ProjectOutline v-if="isReady" class="layout__outline" :items="outline" :selected="step" @go="go" />
      <div ref="main" class="layout__main">
      <p class="guide">{{ GUIDES[step] }}</p>

      <div class="sections">
        <DependencyFileSection
          v-show="step === 'files'"
          id="files"
          :key="`file-${projectId}`"
          :project-id="projectId"
          :latest="project.latest_dependency_file"
          :python-version="project.python_version"
          :files="project.dependency_files"
          @uploaded="onUploaded"
          @removed="refreshLatestFile"
          @analyse="analyse"
        />
        <AnalysisSection
          v-show="step === 'analysis'"
          id="analysis"
          ref="analysisSection"
          :key="`analyses-${projectId}`"
          :project-id="projectId"
          :latest-file="project.latest_dependency_file"
          :project="project"
          @change="runs = $event"
          @running="isAnalysing = $event"
        />
        <section v-show="step === 'todo'" id="todo" class="section stack">
          <h2 class="h2">취약점 대응</h2>
          <ul v-if="todoSteps.length" class="stack">
            <li v-for="item in todoSteps" :key="item.key"><span v-if="item.isOptional" class="tag">권장</span> <strong>{{ item.title }}</strong><br><span class="muted">{{ item.text }}</span></li>
          </ul>
          <p v-else-if="!stages[1].done" class="muted">분석을 마치면 할 일이 표시됩니다.</p>
          <p v-else class="muted">현재 대응할 항목이 없습니다.</p>
          <div v-if="reportRunId" class="actions">
            <RouterLink class="btn" :to="{ name: 'analysis-detail', params: { analysisId: reportRunId } }">결과 보기</RouterLink>
          </div>
        </section>
        <PackageRequests
          v-show="step === 'requests'"
          id="requests"
          :key="`requests-${projectId}`"
          :project-id="projectId"
          :member-count="members.length"
          :project="project"
          @approved="onApproved"
          @change="requests = $event"
          @analyse="analyse"
        />
        <section v-if="project.latest_dependency_file" v-show="step === 'downloads'" id="downloads" class="section stack">
          <h2 class="h2">파일 받기</h2>
          <div><FileDownloads
            :key="`export-${projectId}-${project.latest_dependency_file.id}`"
            :project-id="projectId"
            :project-name="project.name"
            :run-id="reportRunId"
            can-analyse
            @analyse="analyse"
          /></div>
        </section>

        <div v-show="step === 'settings'" id="settings" class="stack">
          <section class="section stack">
            <h2 class="h2">프로젝트 정보</h2>
            <ProjectForm
              v-if="isEditing"
              :project="project"
              submit-label="저장"
              :save="save"
              @cancel="isEditing = false"
            />
            <template v-else>
              <dl class="facts wrap">
                <dt>Python</dt>
                <dd>{{ project.python_version }}</dd>
                <dt>운영체제</dt>
                <dd>{{ platformLabels(project.platforms) }}</dd>
                <dt>소유자</dt>
                <dd>{{ project.owner.username }}</dd>
                <dt>만든 날짜</dt>
                <dd>{{ formatDateTime(project.created_at) }}</dd>
              </dl>
              <div v-if="isOwner" class="actions">
                <button class="btn" type="button" @click="isEditing = true"><AppIcon name="edit" />정보 수정</button>
              </div>
            </template>
          </section>
          <ProjectMembers
            :key="`members-${projectId}`"
            :project-id="projectId"
            :members="members"
            :can-add="isOwner"
            @added="members.push($event)"
          />
          <ProjectDelete v-if="isOwner" :key="`delete-${projectId}`" :project="project" />
        </div>
      </div>
      <div v-if="previousItem || nextItem" class="moves">
        <button v-if="previousItem" class="btn btn--text" type="button" @click="go(previousItem.id)">← {{ previousItem.title }}</button>
        <button v-if="nextItem" class="btn btn--text moves__next" type="button" @click="go(nextItem.id)">{{ nextItem.title }} →</button>
      </div>
      </div>
      </div>
    </template>
  </section>
</template>

<style scoped>
.layout__main { scroll-margin-top: calc(var(--topbar) + 8px); }
.head__icon { margin-right: 10px; vertical-align: -0.14em; color: var(--brand); }
.layout,
.layout__main {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 20px;
  align-content: start;
}

.head {
  display: grid;
  gap: 10px;
  padding: 20px 24px;
  border: 1px solid var(--line);
  border-top: 4px solid var(--brand);
  border-radius: var(--radius);
  background: var(--brand-tint);
}

.head__title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.head .info-tag {
  background: var(--ground);
}

/* 짧은 단계로 바꿔도 페이지가 줄어 화면이 밀리지 않게 한다. */
.layout__main {
  min-height: 100vh;
}

.moves {
  display: flex;
  justify-content: space-between;
  gap: 12px;
}

.moves__next {
  margin-left: auto;
}

.guide {
  padding: 12px 16px;
  border-left: 4px solid var(--brand);
  border-radius: 8px;
  background: var(--brand-tint);
}

/* 단계를 바꿔도 위의 목차가 보이게 한다. */
.sections > * {
  scroll-margin-top: calc(var(--topbar) + 180px);
}

@media (min-width: 1012px) {
  .layout {
    grid-template-columns: 220px minmax(0, 1fr);
    gap: 40px;
  }

  .layout__outline {
    position: sticky;
    top: calc(var(--topbar) + 24px);
    align-self: start;
  }
}

.wrap {
  overflow-wrap: anywhere;
}

.description {
  white-space: pre-line;
}

.environment {
  align-items: center;
}
</style>
