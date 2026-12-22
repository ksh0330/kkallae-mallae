<script setup>
import { computed, ref, watch } from 'vue'
import { parseApiError } from '@/api/errors'
import { getProject, listMembers, updateProject } from '@/api/projects'
import DependencyFileSection from './DependencyFileSection.vue'
import { formatDateTime } from './format'
import { platformLabels } from './platforms'
import ProjectDelete from './ProjectDelete.vue'
import ProjectForm from './ProjectForm.vue'
import ProjectMembers from './ProjectMembers.vue'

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
const isOwner = computed(() => project.value?.role === 'owner')

async function load() {
  const id = props.projectId
  isLoading.value = true
  isMissing.value = false
  isEditing.value = false
  errorMessage.value = ''
  project.value = null
  try {
    const [projectResponse, memberResponse] = await Promise.all([getProject(id), listMembers(id)])
    if (id !== props.projectId) return
    project.value = projectResponse.data
    members.value = memberResponse.data
  } catch (error) {
    if (id !== props.projectId) return
    const parsed = parseApiError(error)
    isMissing.value = parsed.status === 404
    errorMessage.value = isMissing.value
      ? '프로젝트가 없거나 볼 수 있는 권한이 없습니다.'
      : parsed.message
  } finally {
    if (id === props.projectId) isLoading.value = false
  }
}

async function save(values) {
  project.value = (await updateProject(props.projectId, values)).data
  isEditing.value = false
}

watch(() => props.projectId, load, { immediate: true })
</script>

<template>
  <section class="stack">
    <p><RouterLink :to="{ name: 'project-list' }">프로젝트 목록</RouterLink></p>

    <p v-if="isLoading" class="state" role="status">프로젝트를 불러오는 중…</p>
    <div v-else-if="errorMessage" class="state state--error stack" role="alert">
      <p>{{ errorMessage }}</p>
      <button v-if="!isMissing" class="btn" type="button" @click="load">다시 시도</button>
    </div>

    <template v-else>
      <h1 class="h1 wrap">{{ project.name }}</h1>

      <div class="split">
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
            <p v-if="project.description" class="wrap description">{{ project.description }}</p>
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
              <button class="btn" type="button" @click="isEditing = true">정보 수정</button>
            </div>
          </template>
        </section>

        <DependencyFileSection
          :key="`file-${projectId}`"
          :project-id="projectId"
          :latest="project.latest_dependency_file"
          @uploaded="project.latest_dependency_file = $event"
        />
        <ProjectMembers
          class="side"
          :key="`members-${projectId}`"
          :project-id="projectId"
          :members="members"
          :can-add="isOwner"
          @added="members.push($event)"
        />
        <ProjectDelete v-if="isOwner" :key="`delete-${projectId}`" :project="project" />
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
</style>
