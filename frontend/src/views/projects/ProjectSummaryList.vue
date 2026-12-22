<script setup>
import { platformLabels } from './platforms'

defineProps({
  projects: { type: Array, required: true },
})
</script>

<template>
  <ul class="stack project-list">
    <li v-for="project in projects" :key="project.id" class="panel">
      <RouterLink :to="{ name: 'project-detail', params: { projectId: project.id } }">
        {{ project.name }}
      </RouterLink>
      <p class="small muted">
        {{ project.role === 'owner' ? '소유자' : `팀원 · 소유자 ${project.owner.username}` }}
        · Python {{ project.python_version }} · {{ platformLabels(project.platforms) }}
      </p>
    </li>
  </ul>
</template>

<style scoped>
.project-list {
  margin: 0;
  padding: 0;
  list-style: none;
  overflow-wrap: anywhere;
}
</style>
