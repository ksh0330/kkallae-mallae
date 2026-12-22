<script setup>
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'
import { parseApiError } from '@/api/errors'
import { getProject, listMembers, updateProject } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import BackLink from '@/components/BackLink.vue'
import AnalysisSection from './AnalysisSection.vue'
import BaselineExport from './BaselineExport.vue'
import DependencyFileSection from './DependencyFileSection.vue'
import { formatDateTime } from './format'
import { platformLabels } from './platforms'
import ProjectDelete from './ProjectDelete.vue'
import ProjectForm from './ProjectForm.vue'
import ProjectMembers from './ProjectMembers.vue'
import ProjectSummary from './ProjectSummary.vue'
import PackageRequests from './requests/PackageRequests.vue'

const props = defineProps({
  projectId: {
    type: String,
    required: true,
  },
})

const project = ref(null)
const members = ref([])
const isLoading = ref(true)
const errorMessage = ref('')
const isMissing = ref(false)
const isEditing = ref(false)
const requests = ref()
const runs = ref()
const requestList = useTemplateRef('requestList')
const settings = useTemplateRef('settings')
const isOwner = computed(() => project.value?.role === 'owner')

let latestLoad = 0

async function load() {
  const id = props.projectId
  const current = ++latestLoad
  isLoading.value = true
  isMissing.value = false
  isEditing.value = false
  errorMessage.value = ''
  project.value = null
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

    <p v-if="isLoading" class="state" role="status">프로젝트를 불러오는 중…</p>
    <div v-else-if="errorMessage" class="state state--error stack" role="alert">
      <p>{{ errorMessage }}</p>
      <button v-if="!isMissing" class="btn" type="button" @click="load">다시 시도</button>
    </div>

    <template v-else>
      <h1 class="h1 wrap">{{ project.name }}</h1>
      <p v-if="project.description" class="wrap description">{{ project.description }}</p>

      <div class="split">
        <ProjectSummary
          class="side"
          :project="project"
          :member-count="members.length"
          :requests="requests"
          :runs="runs"
          @open-request="requestList.open($event)"
          @open-settings="openSettings"
        />
        <PackageRequests
          ref="requestList"
          :key="`requests-${projectId}`"
          :project-id="projectId"
          :member-count="members.length"
          :project="project"
          @approved="refreshLatestFile"
          @change="requests = $event"
        />
        <AnalysisSection
          :key="`analyses-${projectId}`"
          :project-id="projectId"
          :latest-file-id="project.latest_dependency_file?.id"
          @change="runs = $event"
        />
        <DependencyFileSection
          :key="`file-${projectId}`"
          :project-id="projectId"
          :latest="project.latest_dependency_file"
          @uploaded="project.latest_dependency_file = $event"
        />
        <BaselineExport
          :key="`export-${projectId}-${project.latest_dependency_file?.id}`"
          :project-id="projectId"
          :has-file="Boolean(project.latest_dependency_file)"
        />

        <details ref="settings" class="section">
          <summary>
            <span class="h2">프로젝트 설정</span>
            <span class="small muted">{{ isOwner ? '정보 수정, 팀원, 삭제' : '정보, 팀원' }}</span>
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

summary {
  min-height: 44px;
  cursor: pointer;
}

summary .small {
  display: block;
}

details {
  scroll-margin-top: 72px;
}

details[open] > summary {
  margin-bottom: 16px;
}
</style>
