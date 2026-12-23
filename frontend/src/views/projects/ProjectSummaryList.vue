<script setup>
import AppIcon from '@/components/AppIcon.vue'
import { countSummary } from '@/views/analysis/labels'
import { formatDateTime } from './format'
import { findCurrentRun, findNextSteps, findStages, waitingRequests } from './nextSteps'
import { platformLabels } from './platforms'

const props = defineProps({
  projects: { type: Array, required: true },
  // useProjectOverviews의 결과. 아직 없거나 불러오지 못한 프로젝트는 기본 정보만 보여준다.
  overviews: { type: Object, default: () => ({}) },
})
const emit = defineEmits(['create'])

const KINDS = { new: '새 프로젝트', existing: '기존 프로젝트' }

// 카드에 보여 줄 값. 불러오지 못한 것은 비워 두고 문제가 없는 것처럼 쓰지 않는다.
function card(id) {
  const overview = props.overviews[id]
  if (!overview) return null
  const { project, requests, runs, analysis, members } = overview
  const steps = findNextSteps(overview)
  const run = findCurrentRun(project, runs)
  const isAnalysed = Boolean(run) && run.status !== 'failed'
  return {
    stages: findStages({ project, runs, steps }),
    next: steps[0]?.title,
    waiting: waitingRequests(requests).length,
    analysedAt: runs?.[0]?.created_at,
    members: members?.length,
    affected: isAnalysed ? countSummary(run.summary).affected : null,
    conflicts: isAnalysed && analysis?.id === run.id ? (analysis.conflicts ?? []).length : null,
  }
}
</script>

<template>
  <ul class="cards">
    <li v-for="project in projects" :key="project.id" class="card">
      <div class="top">
        <RouterLink class="card__name" :to="{ name: 'project-detail', params: { projectId: project.id } }">
          {{ project.name }}
        </RouterLink>
        <span v-if="KINDS[project.kind]" class="kind">{{ KINDS[project.kind] }}</span>
      </div>
      <p class="small muted">
        Python {{ project.python_version }} · {{ platformLabels(project.platforms) }}
        <template v-if="card(project.id)?.members"> · 팀원 {{ card(project.id).members }}명</template>
        <template v-if="project.role !== 'owner'"> · 소유자 {{ project.owner.username }}</template>
      </p>
      <template v-if="card(project.id)">
        <ol class="stages" aria-label="진행 단계">
          <li v-for="stage in card(project.id).stages" :key="stage.title" :class="{ done: stage.isDone, now: stage.isCurrent }">
            <AppIcon :name="stage.isDone ? 'check' : stage.icon" :size="16" />{{ stage.title }}
          </li>
        </ol>
        <dl class="state">
          <div>
            <dt>취약점</dt>
            <dd :class="{ bad: card(project.id).affected }">
              {{ card(project.id).affected === null ? '분석 전' : card(project.id).affected ? `패키지 ${card(project.id).affected}개` : '미발견' }}
            </dd>
          </div>
          <div>
            <dt>버전 충돌</dt>
            <dd :class="{ bad: card(project.id).conflicts }">
              {{ card(project.id).conflicts === null ? '분석 전' : card(project.id).conflicts ? `${card(project.id).conflicts}건` : '미발견' }}
            </dd>
          </div>
          <div>
            <dt>승인 대기</dt>
            <dd :class="{ bad: card(project.id).waiting }">{{ card(project.id).waiting }}개</dd>
          </div>
        </dl>
        <p class="next">
          <strong>{{ card(project.id).next ?? '지금 할 일이 없어요' }}</strong>
          <AppIcon name="chevron-right" :size="18" />
        </p>
        <p v-if="card(project.id).analysedAt" class="small muted">마지막 분석 {{ formatDateTime(card(project.id).analysedAt) }}</p>
      </template>
    </li>
    <li class="card card--add">
      <button type="button" @click="emit('create')"><AppIcon name="plus" :size="28" />프로젝트 만들기</button>
    </li>
  </ul>
</template>

<style scoped>
.cards { display: grid; gap: 16px; overflow-wrap: anywhere; }
.card {
  position: relative;
  display: grid;
  align-content: start;
  gap: 14px;
  padding: 20px;
  border: 1px solid var(--line);
  border-top: 4px solid var(--brand);
  border-radius: var(--radius-card);
  background: var(--ground);
}
.card:hover { border-color: var(--brand); }
.top { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.card__name { font-size: var(--fs-lead); font-weight: 800; }
/* 카드 어디를 눌러도 프로젝트가 열린다. */
.card__name::after { content: ''; position: absolute; inset: 0; border-radius: var(--radius-card); }
.kind { flex: none; padding: 2px 10px; border-radius: 99px; background: var(--brand-tint); color: var(--brand); font-size: var(--fs-tag); font-weight: 700; }
.stages { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); gap: 4px; margin: 0; padding: 0; list-style: none; }
.stages li { display: flex; align-items: center; justify-content: center; gap: 6px; padding: 8px 4px; border-bottom: 3px solid var(--line); color: var(--ink-2); font-size: var(--fs-small); }
.stages .done { border-color: var(--brand); color: var(--brand); }
.stages .now { border-color: var(--brand); border-radius: 8px 8px 0 0; background: var(--brand-tint); color: var(--brand); font-weight: 700; }
.state { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; margin: 0; }
.state div { padding: 10px 12px; border-radius: 8px; background: var(--brand-tint); }
.state dt { color: var(--ink-2); font-size: var(--fs-tag); }
.state dd { margin: 0; font-weight: 800; }
.state .bad { color: var(--review); }
.next { display: flex; align-items: center; justify-content: space-between; gap: 8px; color: var(--brand); }
.card--add { padding: 0; border: 2px dashed var(--line-strong); }
.card--add button { display: grid; place-content: center; justify-items: center; gap: 8px; min-height: 120px; border: 0; background: none; color: var(--brand); font: inherit; font-weight: 700; cursor: pointer; }
@media (min-width: 768px) {
  .cards { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
</style>
