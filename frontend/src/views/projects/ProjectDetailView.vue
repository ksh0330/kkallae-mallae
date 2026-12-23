<script setup>
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'
import { useRoute } from 'vue-router'
import { parseApiError } from '@/api/errors'
import { getAnalysis, getProject, listMembers, updateProject } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import AppSkeleton from '@/components/AppSkeleton.vue'
import BackLink from '@/components/BackLink.vue'
import { showToast } from '@/composables/useToast'
import { countSummary } from '@/views/analysis/labels'
import AnalysisSection from './AnalysisSection.vue'
import DependencyFileSection from './DependencyFileSection.vue'
import FileDownloads from './FileDownloads.vue'
import { formatDateTime } from './format'
import { findCurrentRun, findNextSteps, findStages, isUnfixable } from './nextSteps'
import NextSteps from './NextSteps.vue'
import { platformLabels } from './platforms'
import ProjectDelete from './ProjectDelete.vue'
import ProjectForm from './ProjectForm.vue'
import ProjectMembers from './ProjectMembers.vue'
import ProjectProgress from './ProjectProgress.vue'
import PackageRequests from './requests/PackageRequests.vue'

const props = defineProps({
  projectId: {
    type: String,
    required: true,
  },
})

const route = useRoute()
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
const settings = useTemplateRef('settings')
const isOwner = computed(() => project.value?.role === 'owner')

// 최신 분석에서 취약점이 나왔으면 패키지 이름과 바꿀 버전까지 알려 준다.
const analysis = ref(null)
const affectedRunId = computed(() => {
  const run = project.value && findCurrentRun(project.value, runs.value)
  return run && countSummary(run.summary).affected ? run.id : null
})
const reportRunId = computed(() => {
  const run = project.value && findCurrentRun(project.value, runs.value)
  return run && run.status !== 'failed' ? run.id : null
})
const downloadWarning = computed(() => {
  if (!reportRunId.value) return '지금 파일과 팀 환경으로는 아직 분석하지 않았어요.'
  if (!affectedRunId.value) return ''
  return analysis.value && isUnfixable(analysis.value)
    ? '고친 버전이 아직 없는 취약점이 남아 있어요.'
    : '취약한 패키지가 남아 있어요.'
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

// 앞 단계를 끝낸 자리에서 바로 분석을 시작하고, 진행 상황이 보이는 곳으로 옮긴다.
async function analyse() {
  analysisSection.value.run()
  // 위쪽 양식이 접히고 진행 상황이 나타난 뒤의 위치로 옮긴다.
  await nextTick()
  document.getElementById('analysis')?.scrollIntoView()
}

watch(affectedRunId, async (id) => {
  analysis.value = null
  if (!id) return
  try {
    const { data } = await getAnalysis(id)
    if (id === affectedRunId.value) analysis.value = data
  } catch {
    // 이름을 알 수 없으면 개수만 보여준다.
  }
})

// 다른 화면에서 #files 같은 주소로 들어오면 목록이 다 그려진 뒤에 그 구역으로 이동한다.
watch(isReady, async (ready) => {
  // 패키지 화면에서 ?request=이름으로 들어오면 열린 요청 양식으로 이동한다.
  const hash = route.hash || (route.query.request && '#requests')
  if (!ready || !hash) return
  await nextTick()
  // 요청은 목록보다 먼저 열려 위쪽 내용이 늘어나면 밀려난다. 다 그려진 뒤에 다시 맞춘다.
  const id = hash.startsWith('#request-') ? 'request-heading' : hash.slice(1)
  document.getElementById(id)?.scrollIntoView()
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
}

// 승인으로 생긴 새 의존성 파일을 보여준다. 실패해도 승인 결과는 이미 화면에 있다.
async function refreshLatestFile() {
  const current = latestLoad
  try {
    const { data } = await getProject(props.projectId)
    if (current === latestLoad && project.value) {
      project.value.latest_dependency_file = data.latest_dependency_file
    }
  } catch {
    // 다음에 화면을 열 때 다시 불러온다.
  }
}

async function openSettings() {
  settings.value.open = true
  await nextTick()
  settings.value.scrollIntoView({ block: 'start' })
  settings.value.querySelector('summary').focus({ preventScroll: true })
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
      <h1 class="h1 wrap">{{ project.name }}</h1>
      <p v-if="project.description" class="wrap description">{{ project.description }}</p>
      <div class="info-tags environment">
        <span class="info-tag">Python {{ project.python_version }}</span>
        <span class="info-tag">{{ platformLabels(project.platforms) }}</span>
        <span class="info-tag">팀원 {{ members.length }}명</span>
        <button class="btn btn--small" type="button" @click="openSettings"><AppIcon name="edit" :size="16" />설정</button>
      </div>

      <!-- 요청과 분석을 다 불러온 뒤 한 번에 보여줘 아래 내용이 여러 번 밀리지 않게 한다. -->
      <template v-if="isReady">
        <ProjectProgress :stages="stages" />
        <NextSteps v-if="nextSteps.length" :steps="nextSteps" can-analyse @analyse="analyse" />
        <p v-else-if="requests && runs && !isAnalysing" class="panel">지금 할 일이 없습니다.</p>
      </template>

      <div class="sections">
        <DependencyFileSection
          id="files"
          :key="`file-${projectId}`"
          :project-id="projectId"
          :latest="project.latest_dependency_file"
          :python-version="project.python_version"
          @uploaded="project.latest_dependency_file = $event"
          @analyse="analyse"
        />
        <AnalysisSection
          id="analysis"
          ref="analysisSection"
          :key="`analyses-${projectId}`"
          :project-id="projectId"
          :latest-file="project.latest_dependency_file"
          :project="project"
          @change="runs = $event"
          @running="isAnalysing = $event"
        />
        <PackageRequests
          id="requests"
          :key="`requests-${projectId}`"
          :project-id="projectId"
          :member-count="members.length"
          :project="project"
          @approved="refreshLatestFile"
          @change="requests = $event"
          @analyse="analyse"
        />
        <section v-if="project.latest_dependency_file" class="section">
          <FileDownloads
            :key="`export-${projectId}-${project.latest_dependency_file.id}`"
            :project-id="projectId"
            :project-name="project.name"
            :run-id="reportRunId"
            :warning="downloadWarning"
          />
        </section>

        <details ref="settings" class="section">
          <summary>
            <span class="h2">프로젝트 설정</span>
          </summary>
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
        </details>
      </div>
    </template>
  </section>
</template>

<style scoped>
.wrap {
  overflow-wrap: anywhere;
}

.description {
  white-space: pre-line;
}

.environment {
  align-items: center;
}

summary {
  min-height: 44px;
  font-size: var(--fs-h2);
}

details {
  scroll-margin-top: calc(var(--topbar) + 16px);
}

details[open] > summary {
  margin-bottom: 16px;
}
</style>
