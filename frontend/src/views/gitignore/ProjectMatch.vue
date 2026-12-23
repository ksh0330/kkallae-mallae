<script setup>
import AppSkeleton from '@/components/AppSkeleton.vue'
import { ref } from 'vue'
import { suggestTemplates } from '@/api/gitignore'
import ErrorText from '@/components/ErrorText.vue'
import { useProjects } from '@/composables/useProjects'
import { useSubmit } from '@/composables/useSubmit'

// 프로젝트를 고르면 저장된 운영체제와 패키지에 맞는 항목을 알려준다.
const emit = defineEmits(['suggest'])
const { projects, isLoading, errorMessage, load } = useProjects()
const projectId = ref('')
const { isPending, message, submit } = useSubmit(async () => {
  emit('suggest', projectId.value ? (await suggestTemplates(projectId.value)).data : { templates: [], packages: [] })
})
</script>

<template>
  <AppSkeleton v-if="isLoading" kind="rows" :rows="1" />
  <div v-else-if="errorMessage" class="stack" role="alert">
    <p>{{ errorMessage }}</p>
    <button class="btn" type="button" @click="load">다시 시도</button>
  </div>
  <p v-else-if="!projects.length" class="muted">
    <RouterLink :to="{ name: 'project-list', query: { new: '1' } }">프로젝트를 만들면</RouterLink> 알맞은 항목을 골라 드립니다.
  </p>
  <div v-else class="field">
    <label for="gitignore-project">내 프로젝트에 맞추기</label>
    <select id="gitignore-project" v-model="projectId" class="input" :disabled="isPending" @change="submit">
      <option value="">프로젝트를 고르세요</option>
      <option v-for="project in projects" :key="project.id" :value="project.id">{{ project.name }}</option>
    </select>
    <ErrorText v-if="message" class="small">{{ message }}</ErrorText>
  </div>
</template>
