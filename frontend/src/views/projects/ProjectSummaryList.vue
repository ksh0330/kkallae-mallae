<script setup>
import AppIcon from '@/components/AppIcon.vue'
import { findCurrentRun, runSegments, waitingRequests } from './nextSteps'
import { platformLabels } from './platforms'
import StatusBar from './StatusBar.vue'

const props = defineProps({
  projects: { type: Array, required: true },
  // useProjectOverviews의 결과. 아직 없거나 불러오지 못한 프로젝트는 기본 정보만 보여준다.
  overviews: { type: Object, default: () => ({}) },
})

const waitingCount = (id) => waitingRequests(props.overviews[id]?.requests).length

function latestSummary(id) {
  const overview = props.overviews[id]
  const run = overview && findCurrentRun(overview.project, overview.runs)
  return run && run.status !== 'failed' ? run.summary : null
}
</script>

<template>
  <ul class="cards">
    <li v-for="project in projects" :key="project.id" class="card">
      <RouterLink class="card__name" :to="{ name: 'project-detail', params: { projectId: project.id } }">
        {{ project.name }}
      </RouterLink>
      <ul class="info-tags">
        <li class="info-tag">
          <AppIcon :name="project.role === 'owner' ? 'user' : 'users'" :size="16" />
          {{ project.role === 'owner' ? '소유자' : `팀원 · 소유자 ${project.owner.username}` }}
        </li>
        <li class="info-tag">Python {{ project.python_version }}</li>
        <li class="info-tag">{{ platformLabels(project.platforms) }}</li>
        <li v-if="waitingCount(project.id)" class="info-tag">
          <AppIcon name="clock" :size="16" />승인을 기다리는 요청 {{ waitingCount(project.id) }}개
        </li>
      </ul>
      <StatusBar v-if="latestSummary(project.id)" :segments="runSegments(latestSummary(project.id), overviews[project.id].project.latest_dependency_file)" />
    </li>
  </ul>
</template>

<style scoped>
.cards {
  display: grid;
  gap: 12px;
  overflow-wrap: anywhere;
}

.card {
  position: relative;
  display: grid;
  align-content: start;
  gap: 12px;
  padding: 16px;
  border: 1px solid transparent;
  border-radius: var(--radius-card);
  background: var(--brand-tint);
}

.card:hover {
  border-color: var(--brand);
}

.card__name {
  justify-self: start;
  font-size: max(18px, var(--fs-name));
  font-weight: 700;
}

/* 카드 어디를 눌러도 프로젝트가 열린다. */
.card__name::after {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: var(--radius-card);
}

@media (min-width: 768px) {
  .cards {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

</style>
