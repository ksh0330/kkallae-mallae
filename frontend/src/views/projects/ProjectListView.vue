<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { createProject } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import { useProjects } from '@/composables/useProjects'
import ProjectForm from './ProjectForm.vue'
import ProjectSummaryList from './ProjectSummaryList.vue'

const route = useRoute()
const router = useRouter()
const { projects, isLoading, errorMessage, load } = useProjects()
// 다른 화면에서도 /projects?new=1로 만들기 폼을 바로 열 수 있다.
const isCreating = computed(() => route.query.new === '1')
const createSection = ref(null)
const createButton = ref(null)

const focusForm = () => createSection.value?.querySelector('input')?.focus()

async function cancel() {
  await router.replace({ name: 'project-list' })
  await nextTick()
  createButton.value?.focus()
}

async function save(values) {
  const { data } = await createProject(values)
  // 응답 전에 다른 화면으로 이동했으면 그대로 둔다.
  if (router.currentRoute.value.name === 'project-list') {
    await router.replace({ name: 'project-detail', params: { projectId: data.id } })
  }
}

onMounted(focusForm)
watch(isCreating, focusForm, { flush: 'post' })
</script>

<template>
  <section class="stack">
    <h1 class="h1">프로젝트</h1>
    <p class="muted">팀이 쓰는 패키지를 한곳에서 확인하고, 새 패키지를 넣을지 함께 결정합니다.</p>

    <div v-if="!isCreating" class="actions">
      <button
        ref="createButton"
        class="btn btn--main"
        type="button"
        @click="router.push({ name: 'project-list', query: { new: '1' } })"
      >
        <AppIcon name="plus" />새 프로젝트
      </button>
    </div>
    <section v-else ref="createSection" class="section stack">
      <h2 class="h2">새 프로젝트</h2>
      <ProjectForm submit-label="만들기" :save="save" @cancel="cancel" />
    </section>

    <section class="section" aria-label="내 프로젝트">
      <p v-if="isLoading" class="state" role="status">프로젝트를 불러오는 중…</p>
      <div v-else-if="errorMessage" class="state state--error stack" role="alert">
        <p>{{ errorMessage }}</p>
        <button class="btn" type="button" @click="load">다시 시도</button>
      </div>
      <p v-else-if="!projects.length" class="state">
        아직 프로젝트가 없습니다. 새로 만들거나, 팀원에게 내 사용자명을 알려 추가해 달라고 하세요.
      </p>
      <ProjectSummaryList v-else :projects="projects" />
    </section>
  </section>
</template>
