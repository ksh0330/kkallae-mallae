<script setup>
import { computed } from 'vue'
import { useProjectOverviews } from '@/composables/useProjectOverviews'
import { useProjects } from '@/composables/useProjects'
import NextSteps from '@/views/projects/NextSteps.vue'
import ProjectSummaryList from '@/views/projects/ProjectSummaryList.vue'

const RECENT_COUNT = 5
const { projects, isLoading, errorMessage, load } = useProjects()
const recentProjects = computed(() => projects.value.slice(0, RECENT_COUNT))
const { overviews, steps } = useProjectOverviews(projects)
</script>

<template>
  <NextSteps :steps="steps" show-project />
  <section class="section stack">
    <h2 class="h2">최근 프로젝트</h2>
    <p v-if="isLoading" class="state" role="status">프로젝트를 불러오는 중…</p>
    <div v-else-if="errorMessage" class="state state--error stack" role="alert">
      <p>{{ errorMessage }}</p>
      <button class="btn" type="button" @click="load">다시 시도</button>
    </div>
    <p v-else-if="!projects.length" class="state">아직 프로젝트가 없습니다.</p>
    <ProjectSummaryList v-else :projects="recentProjects" :overviews="overviews" />
    <p v-if="projects.length">
      <RouterLink :to="{ name: 'project-list' }">전체 프로젝트 보기 ({{ projects.length }})</RouterLink>
    </p>
  </section>
</template>
