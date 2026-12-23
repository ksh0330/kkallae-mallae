<script setup>
import AppSkeleton from '@/components/AppSkeleton.vue'
import { ref, watch } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import { useProjects } from '@/composables/useProjects'
import { useAuthStore } from '@/stores/auth'
import { saveProject, savedProject } from './remember'

// 프로젝트를 골라 이 패키지의 추가 요청 양식으로 이동한다. 로그인한 사용자에게만 쓴다.
defineProps({
  name: { type: String, required: true },
})

const { projects, isLoading, errorMessage, load } = useProjects()
const userId = useAuthStore().user?.id
const projectId = ref('')

watch(projects, (list) => {
  const last = savedProject('request', userId)
  projectId.value = (list.find(({ id }) => id === last) ?? list[0])?.id ?? ''
})
</script>

<template>
  <AppSkeleton v-if="isLoading" kind="rows" :rows="1" />
  <div v-else-if="errorMessage" class="stack" role="alert">
    <p>{{ errorMessage }}</p>
    <button class="btn" type="button" @click="load">다시 시도</button>
  </div>
  <p v-else-if="!projects.length">
    <RouterLink :to="{ name: 'project-list', query: { new: '1' } }">프로젝트를 만들면</RouterLink> 추가 요청을 올릴 수
    있습니다.
  </p>
  <div v-else class="form-row request">
    <div class="field">
      <label for="request-project">이 패키지를 요청할 프로젝트</label>
      <select
        id="request-project"
        v-model="projectId"
        class="input"
        @change="saveProject('request', userId, projectId)"
      >
        <option v-for="project in projects" :key="project.id" :value="project.id">{{ project.name }}</option>
      </select>
    </div>
    <RouterLink
      class="btn btn--main"
      :to="{ name: 'project-detail', params: { projectId }, query: { request: name } }"
    >
      <AppIcon name="plus" />이 패키지 요청하기
    </RouterLink>
  </div>
</template>

<style scoped>
.request {
  max-width: 480px;
}
</style>
