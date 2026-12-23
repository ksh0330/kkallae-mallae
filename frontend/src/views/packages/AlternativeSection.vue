<script setup>
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { parseApiError } from '@/api/errors'
import { listAlternatives } from '@/api/packages'
import { listProjects } from '@/api/projects'
import AppSkeleton from '@/components/AppSkeleton.vue'
import TaskProgress from '@/components/TaskProgress.vue'
import { useAuthStore } from '@/stores/auth'
import { platformLabels } from '@/views/projects/platforms'
import { INSTALL, SECURITY, daysAgoIsOld, formatDate } from './labels'
import { plainSummary } from './plainNames'
import { saveProject, savedProject } from './remember'
import StatusTag from './StatusTag.vue'

const props = defineProps({
  name: { type: String, required: true },
})

const route = useRoute()
const authStore = useAuthStore()
const projects = ref([])
const projectId = ref(savedProject('alternatives', authStore.user?.id))
const alternatives = ref([])
const isLoading = ref(false)
const errorMessage = ref('')
const projectError = ref('')
let latest = 0

async function loadProjects() {
  projectError.value = ''
  try {
    projects.value = (await listProjects()).data
    // 그사이 지워졌거나 나온 프로젝트이면 고르지 않은 상태로 돌린다.
    if (!projects.value.some(({ id }) => id === projectId.value)) projectId.value = ''
  } catch (error) {
    projectError.value = parseApiError(error).message
  }
}

async function load() {
  const request = ++latest
  isLoading.value = true
  errorMessage.value = ''
  alternatives.value = []
  try {
    const { data } = await listAlternatives(props.name, projectId.value)
    if (request === latest) alternatives.value = data.alternatives
  } catch (error) {
    if (request === latest) errorMessage.value = parseApiError(error).message
  } finally {
    if (request === latest) isLoading.value = false
  }
}

// 분류는 마지막 단계만 보여준다. 예: Internet :: WWW/HTTP
const shared = (item) => [...new Set(item.shared.map((term) => term.split(' :: ').at(-1)))].join(', ')

watch(() => authStore.isAuthenticated, (isAuthenticated) => isAuthenticated && loadProjects(), { immediate: true })
watch(
  [() => props.name, projectId, () => authStore.isAuthenticated],
  () => authStore.isAuthenticated && load(),
  { immediate: true },
)
</script>

<template>
  <section class="section stack" aria-labelledby="alternatives-title">
    <h2 id="alternatives-title" class="h2">비슷한 패키지</h2>
    <p v-if="!authStore.isAuthenticated" class="state">
      <RouterLink :to="{ name: 'login', query: { redirect: route.fullPath } }">로그인</RouterLink>하면 대체 후보와 내
      프로젝트에서 같이 설치되는지 볼 수 있습니다.
    </p>
    <template v-else>
      <p class="lines small muted">
        <span>PyPI의 설명과 분류가 비슷한 패키지입니다. </span>
        <span>사용법이 달라서 바꾸려면 코드를 고쳐야 할 수 있습니다. </span>
      </p>
      <div v-if="projects.length" class="field project">
        <label for="alternative-project">같이 설치되는지 확인할 내 프로젝트</label>
        <select
          id="alternative-project"
          v-model="projectId"
          class="input"
          @change="saveProject('alternatives', authStore.user?.id, projectId)"
        >
          <option value="">선택 안 함</option>
          <option v-for="project in projects" :key="project.id" :value="project.id">{{ project.name }}</option>
        </select>
      </div>
      <p v-if="projectError" class="small muted" role="alert">
        프로젝트 목록을 불러오지 못했습니다. {{ projectError }}
      </p>

      <TaskProgress
        v-if="isLoading && projectId"
        pending
        title="내 프로젝트에 같이 설치되는지 확인하는 중"
        :steps="['비슷한 패키지 찾기', '팀 환경마다 같이 설치되는지 계산하기']"
      />
      <AppSkeleton v-else-if="isLoading" kind="rows" />
      <div v-else-if="errorMessage" class="state state--error stack" role="alert">
        <p>{{ errorMessage }}</p>
        <button class="btn" type="button" @click="load">다시 시도</button>
      </div>
      <p v-else-if="!alternatives.length" class="state">
        수집한 패키지 중에 추천할 만큼 비슷한 것이 없습니다.
      </p>
      <ul v-else>
        <li v-for="item in alternatives" :key="item.package" class="reason">
          <p class="line">
            <RouterLink class="name" :to="{ name: 'package-detail', params: { name: item.package } }">
              {{ item.package }}
            </RouterLink>
            <span class="pkg">{{ item.version }}</span>
            <StatusTag :tone="SECURITY[item.security_status].tone">
              {{ SECURITY[item.security_status].text }}
            </StatusTag>
          </p>
          <p v-if="plainSummary(item.package) || item.summary">{{ plainSummary(item.package) || item.summary }}</p>
          <p class="small muted">공통점: {{ shared(item) }}</p>
          <p class="small muted">
            최근 배포: {{ formatDate(item.latest_released_at) }}
            <template v-if="daysAgoIsOld(item.latest_released_at)">(2년 넘게 새 버전 없음)</template>
          </p>
          <ul v-if="item.environments.length" class="line small">
            <li v-for="env in item.environments" :key="env.platform" class="line">
              {{ platformLabels([env.platform]) }}
              <StatusTag :tone="INSTALL[env.status].tone">{{ INSTALL[env.status].text }}</StatusTag>
            </li>
          </ul>
        </li>
      </ul>
    </template>
  </section>
</template>

<style scoped>
a {
  text-decoration: underline;
}

.project {
  max-width: 420px;
}

.line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 12px;
}

.name {
  font-weight: 700;
}
</style>
