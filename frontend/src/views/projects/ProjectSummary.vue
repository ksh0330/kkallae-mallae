<script setup>
import { computed } from 'vue'
import { RUN_STATUS, runSummary } from '@/views/analysis/labels'
import { formatDateTime } from './format'
import { platformLabels } from './platforms'
import VerdictLabel from './requests/VerdictLabel.vue'
import { findVerdict } from './requests/verdicts'

const VISIBLE_REQUESTS = 3

// requests와 runs는 불러오는 중이면 undefined, 불러오지 못했으면 null이다. 실패를 0개로 보여주지 않는다.
const props = defineProps({
  project: { type: Object, required: true },
  memberCount: { type: Number, required: true },
  requests: { type: Array, default: undefined },
  runs: { type: Array, default: undefined },
})
defineEmits(['open-request', 'open-settings'])

// 차단된 요청은 승인할 수 없으므로 승인을 기다리는 요청에 넣지 않는다.
const pending = computed(() => props.requests?.filter(({ status }) => status === 'pending') ?? [])
const groups = computed(() => {
  const waiting = pending.value.filter(({ verdict }) => verdict !== 'block')
  const blocked = pending.value.filter(({ verdict }) => verdict === 'block')
  return [
    { title: '승인을 기다리는 요청', items: waiting },
    ...(blocked.length ? [{ title: '차단되어 승인할 수 없는 요청', items: blocked }] : []),
  ]
})
const latestRun = computed(() => props.runs?.[0])
const latestFileId = computed(() => props.project.latest_dependency_file?.id)
</script>

<template>
  <aside class="summary" aria-label="프로젝트 요약">
    <section v-for="group in groups" :key="group.title" class="waiting">
      <h2>
        {{ group.title }}
        <span v-if="requests" class="count">{{ group.items.length }}</span>
      </h2>
      <p v-if="requests === undefined" class="muted">불러오는 중…</p>
      <p v-else-if="requests === null">요청을 불러오지 못했습니다.</p>
      <p v-else-if="!group.items.length" class="muted">지금은 없습니다.</p>
      <ul v-else>
        <li v-for="request in group.items.slice(0, VISIBLE_REQUESTS)" :key="request.id">
          <button class="request" type="button" @click="$emit('open-request', request.id)">
            <span class="request__name">{{ request.requirement }}</span>
            <span class="tag" :class="`v-${findVerdict(request.verdict).value}`">
              <VerdictLabel :value="request.verdict" />
            </span>
          </button>
        </li>
      </ul>
      <p v-if="group.items.length > VISIBLE_REQUESTS" class="small muted">
        {{ group.items.length - VISIBLE_REQUESTS }}개 더 있습니다.
      </p>
    </section>

    <section>
      <h2>최근 취약점 분석</h2>
      <p v-if="runs === undefined" class="muted">불러오는 중…</p>
      <p v-else-if="runs === null">분석 결과를 불러오지 못했습니다.</p>
      <p v-else-if="!latestRun" class="muted">
        {{ latestFileId ? '아직 분석하지 않았습니다.' : '의존성 파일을 올리면 분석할 수 있습니다.' }}
      </p>
      <template v-else>
        <p v-if="latestRun.status !== 'partial'">{{ RUN_STATUS[latestRun.status]?.text }}</p>
        <p v-for="part in runSummary(latestRun)" :key="part">{{ part }}</p>
        <p v-if="latestFileId && latestRun.dependency_file !== latestFileId" class="lines small">
          <span>그 뒤에 의존성 파일이 바뀌었습니다. </span>
          <span>다시 분석해 보세요. </span>
        </p>
        <RouterLink class="link small" :to="{ name: 'analysis-detail', params: { analysisId: latestRun.id } }">
          {{ formatDateTime(latestRun.created_at) }} 결과 보기
        </RouterLink>
      </template>
    </section>

    <section>
      <h2>팀 환경</h2>
      <dl class="facts">
        <dt>Python</dt>
        <dd>{{ project.python_version }}</dd>
        <dt>운영체제</dt>
        <dd>{{ platformLabels(project.platforms) }}</dd>
        <dt>팀원</dt>
        <dd>{{ memberCount }}명</dd>
      </dl>
      <button class="link small" type="button" @click="$emit('open-settings')">팀원과 설정 보기</button>
    </section>
  </aside>
</template>

<style scoped>
.summary { margin-top: 12px; padding: 4px 20px; border-radius: 12px; background: var(--brand-tint); }
section { padding-block: 18px; }
section + section { border-top: 1px solid var(--line); }
h2 { margin-bottom: 8px; font-size: var(--fs-side); font-weight: 700; }
.count { margin-left: 4px; color: var(--brand); }
p { overflow-wrap: anywhere; }
.request {
  display: flex; align-items: center; justify-content: space-between; gap: 12px; width: 100%; min-height: 44px; padding: 0;
  border: 0; background: none; color: inherit; font: inherit; text-align: left; cursor: pointer;
}
.request__name { min-width: 0; font-weight: 600; text-decoration: underline; text-underline-offset: 4px; overflow-wrap: anywhere; }
.request .tag { flex: none; }
.link {
  display: inline-flex; align-items: center; min-height: 44px; margin-bottom: -10px; padding: 0; border: 0; background: none;
  color: var(--brand); font-family: inherit; text-decoration: underline; text-underline-offset: 4px; cursor: pointer;
}
/* 한 단 화면에서는 바로 아래에 요청 목록이 있으므로 되풀이하지 않는다 */
@media (max-width: 1011px) {
  .waiting { display: none; }
  .waiting + section { border-top: 0; }
}
@media (min-width: 1012px) {
  .summary { position: sticky; top: calc(var(--topbar) + 24px); margin-top: 28px; }
}
</style>
