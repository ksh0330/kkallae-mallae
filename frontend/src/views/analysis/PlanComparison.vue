<script setup>
import AppIcon from '@/components/AppIcon.vue'
import { computed } from 'vue'
import SentenceLines from '@/components/SentenceLines.vue'
import StatusTag from '@/views/packages/StatusTag.vue'
import { unreadPackages } from '@/views/projects/dependencyFile'
import { plainSummary } from '@/views/packages/plainNames'
import { PLAN_STATUS, PLATFORM, STRATEGY, countAdvisories, currentAdvisories } from './labels'
import PlanActions from './PlanActions.vue'

const props = defineProps({
  plans: { type: Array, required: true },
  items: { type: Array, required: true },
  run: { type: Object, required: true },
  // 지난 분석이면 적용 버튼을 보여주지 않는다.
  readonly: { type: Boolean, default: false },
})

const hasChanges = computed(() => props.plans.some((plan) => plan.changes.length))
const isResolved = computed(() => props.plans.every((plan) => plan.status === 'resolved'))

// 서버가 규칙으로 고른 안. 응답에 없거나 null이면 추천 표시 없이 두 안을 똑같이 보여준다.
const recommendation = computed(() => props.run.recommendation ?? null)
// 추천 이유를 아이콘과 수로 보여준다.
const facts = computed(() => {
  const { remaining_vulnerabilities: left, major_changes: major, unclear_vulnerabilities: unclear } = recommendation.value
  const conflicts = props.run.conflicts?.length && recommended.value?.status === 'resolved'
  return [
    ...(conflicts ? [{ tone: 'pass', icon: 'check', text: '버전 충돌 해결' }] : []),
    left ? { tone: 'review', icon: 'alert', text: `남는 취약점 ${left}개` } : { tone: 'pass', icon: 'check', text: '남는 취약점 없음' },
    major ? { tone: 'review', icon: 'refresh', text: `주 버전 변경 ${major}개` } : { tone: 'pass', icon: 'check', text: '주 버전 유지' },
    ...(unclear ? [{ tone: 'unknown', icon: 'info', text: `판정 못 함 ${unclear}개` }] : []),
  ]
})
const recommended = computed(() => props.plans.find(({ strategy }) => strategy === recommendation.value?.strategy))

const remainingCount = (plan, item, name, judgement) =>
  countAdvisories(item, [
    ...new Set(
      plan.remaining
        .filter((entry) => entry.package === name && entry.judgement === judgement)
        .flatMap((entry) => entry.evidence_ids),
    ),
  ])

// 보통은 버전 하나. 환경마다 다르면 버전별로 나누고, 바뀌지 않는 환경도 빠뜨리지 않고 적는다.
function versionsOf(plan, changes, from) {
  if (!changes.length) return [{ version: from, where: '' }]
  const split = changes.filter((change) => change.environments)
  if (!split.length) return [{ version: changes[0].to, where: '' }]
  const key = (env) => `${env.platform} ${env.python_version}`
  const covered = new Set(split.flatMap((change) => change.environments.map(key)))
  const rest = plan.environments.filter((env) => !covered.has(key(env)))
  const names = (environments) => {
    const platforms = environments.map((env) => PLATFORM[env.platform] || env.platform)
    return new Set(plan.environments.map((env) => env.python_version)).size > 1
      ? environments.map((env, index) => `${platforms[index]}, Python ${env.python_version}`).join(' / ')
      : platforms.join(', ')
  }
  return [
    ...split.map((change) => ({ version: change.to, where: names(change.environments) })),
    ...(rest.length ? [{ version: '그대로', where: names(rest) }] : []),
  ]
}

// 파일에 없는 패키지의 지금 버전에 있는 취약점 수
function installedAdvisories(name) {
  const entry = props.run.transitive?.find((found) => found.package === name && found.security_status === 'affected')
  return entry ? `취약점 ${new Set(entry.findings.map((finding) => finding.group_id)).size}개` : ''
}

// 어느 안에서든 버전이 바뀌거나 취약점이 남는 패키지만 비교한다.
const rows = computed(() => {
  // 같은 패키지를 두 파일에 적었으면 바꾸기 전 버전(changes의 from)을 적은 줄을 현재로 본다.
  // 그런 줄이 없으면 취약점이 더 많은 줄을 쓴다.
  const replaced = new Set(props.plans.flatMap((plan) => plan.changes.map((change) => `${change.package}==${change.from}`)))
  const affected = (item) => item.findings.filter((finding) => finding.judgement === 'affected').length
  const weight = (item) => [replaced.has(`${item.normalized_name}==${item.pinned_version}`), affected(item)]
  const current = new Map(
    [...props.items]
      .sort((a, b) => weight(a)[0] - weight(b)[0] || weight(a)[1] - weight(b)[1])
      .map((item) => [item.normalized_name, item]),
  )
  const names = new Set(
    props.plans.flatMap((plan) => [
      ...plan.changes.map((change) => change.package),
      ...plan.remaining.map((entry) => entry.package),
    ]),
  )
  return [...names]
    .map((name) => {
      const item = current.get(name)
      const installed = props.run.transitive?.find((entry) => entry.package === name)
      const changes = props.plans.map((plan) => plan.changes.filter((change) => change.package === name))
      const kept = props.plans.map((plan) => plan.remaining.find((entry) => entry.package === name)?.version)
      const from =
        [...new Set(changes.flat().map((change) => change.from))].join(', ') ||
        item?.pinned_version ||
        kept.find(Boolean) ||
        ''
      return {
        name,
        direct: Boolean(item),
        from,
        current: item ? currentAdvisories(item) : installedAdvisories(name),
        cells: props.plans.map((plan, index) => ({
          strategy: plan.strategy,
          versions: versionsOf(plan, changes[index], from),
          changed: changes[index].length > 0,
          major: changes[index].some((change) => change.major),
          count: remainingCount(plan, item ?? installed, name, 'affected'),
          unclear: remainingCount(plan, item ?? installed, name, 'unknown'),
          confirmed: plan.status === 'resolved',
        })),
      }
    })
    .sort((a, b) => Number(b.direct) - Number(a.direct) || a.name.localeCompare(b.name))
})

const usable = (plan) => plan.environments.every((environment) => environment.status === 'resolved')

</script>

<template>
  <section id="plans" class="section stack" aria-labelledby="plans-title">
    <h3 id="plans-title" class="h2">{{ hasChanges ? '버전 변경: 두 가지 방법' : '버전 변경' }}</h3>
    <p v-if="!hasChanges">
      {{ !isResolved
        ? '함께 설치되는 조합을 확인하지 못해 변경할 버전을 정하지 못했습니다.'
        : plans.some((plan) => plan.remaining.length) ? '취약점을 줄일 수 있는 버전이 아직 없습니다.' : '변경해야 하는 버전이 없습니다.' }}
    </p>
    <template v-else>
    <div v-if="recommended" class="pick">
      <p class="pick__title">
        <span class="badge">추천</span>
        <strong>{{ STRATEGY[recommended.strategy].title }}</strong>
      </p>
      <ul class="pick__facts">
        <li v-for="fact in facts" :key="fact.text" :class="`v-${fact.tone}`">
          <AppIcon :name="fact.icon" :size="18" />{{ fact.text }}
        </li>
      </ul>
      <PlanActions v-if="!readonly && usable(recommended)" :run="run" :plan="recommended" main />
    </div>
    <p v-else-if="unreadPackages(run.source_file).length" class="lines">
      <span>파일에서 읽지 못한 패키지가 있어 어느 방법이 나은지 추천하지 않습니다. </span>
      <span>아래 표는 읽은 패키지만 계산한 결과입니다. </span>
    </p>
    <div class="table-scroll" tabindex="0" role="region" aria-labelledby="plans-title">
      <table>
        <thead>
          <tr>
            <th scope="col">패키지</th>
            <th scope="col">현재</th>
            <th v-for="plan in plans" :key="plan.strategy" scope="col" :class="{ picked: plan === recommended }">
              <span class="plan-name">{{ STRATEGY[plan.strategy].title }} <span v-if="plan === recommended" class="badge">추천</span></span>
              <span class="plan-hint"><SentenceLines :text="STRATEGY[plan.strategy].hint" /></span>
              <StatusTag :tone="PLAN_STATUS[plan.status].tone">{{ PLAN_STATUS[plan.status].text }}</StatusTag>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in rows" :key="row.name">
            <th scope="row">
              {{ row.name }}
              <span v-if="plainSummary(row.name)" class="sub">{{ plainSummary(row.name) }}</span>
              <span v-if="!row.direct" class="sub">파일에 없지만 함께 설치됨</span>
            </th>
            <td>
              <span class="version">{{ row.from }}</span>
              <span v-if="row.current" class="sub">{{ row.current }}</span>
            </td>
            <td v-for="cell in row.cells" :key="cell.strategy" :data-plan="STRATEGY[cell.strategy].title" :class="{ changed: cell.changed, picked: cell.strategy === recommended?.strategy }">
              <template v-for="item in cell.versions" :key="item.version + item.where">
                <span class="version">{{ item.version }}</span>
                <span v-if="item.where" class="sub where">{{ item.where }}</span>
              </template>
              <span v-if="cell.major" class="major">맨 앞 숫자 변경(주 버전)</span>
              <span v-if="cell.count" class="sub left">취약점 {{ cell.count }}개 남음</span>
              <span v-else-if="cell.confirmed && !cell.unclear" class="sub clear">남은 취약점 없음</span>
              <span v-else-if="!cell.unclear" class="sub">확인하지 못함</span>
              <span v-if="cell.unclear" class="sub left">해당하는지 모르는 취약점 {{ cell.unclear }}개</span>
            </td>
          </tr>
        </tbody>
        <tfoot>
          <tr>
            <th scope="row" colspan="2">운영체제와 Python별 결과</th>
            <td v-for="plan in plans" :key="plan.strategy" :class="{ picked: plan === recommended }">
              <ul class="environments">
                <li v-for="env in plan.environments" :key="env.platform + env.python_version">
                  {{ PLATFORM[env.platform] || env.platform }}, Python {{ env.python_version }}:
                  {{ PLAN_STATUS[env.status].text }}
                </li>
              </ul>
              <PlanActions v-if="!readonly && plan !== recommended && plan.changes.length && usable(plan)" :run="run" :plan="plan" />
            </td>
          </tr>
        </tfoot>
      </table>
    </div>
    <details class="more small">
      <summary>계산 방법 설명</summary>
      <p class="lines muted">
        <span>프로젝트의 운영체제와 Python에서 함께 설치되는 버전을 계산했습니다. </span>
        <span>취약점은 공개 취약점 목록(OSV)에서 찾습니다. </span>
        <span>같은 취약점이 두 곳에 등록돼 있으면 1개로 셉니다. </span>
      </p>
    </details>
    </template>
  </section>
</template>

<style scoped>
table {
  width: 100%;
  border-collapse: collapse;
  font-variant-numeric: tabular-nums;
}

th,
td {
  padding: 13px 12px;
  text-align: left;
  vertical-align: top;
  border-bottom: 1px solid var(--line);
}

thead th {
  vertical-align: bottom;
  border-bottom-color: var(--line-strong);
}

/* 좁은 화면에서 패키지 이름이 글자 중간에서 끊기지 않게 한다. */
tbody th {
  min-width: 8rem;
}

tfoot th,
tfoot td {
  border-bottom: 0;
}

.plan-name,
.plan-hint,
.sub,
.major {
  display: block;
}

.plan-hint,
.sub,
.major,
.environments {
  font-size: var(--fs-small);
}

.plan-hint,
.sub {
  font-weight: 400;
  color: var(--ink-2);
}

.plan-hint {
  margin-bottom: 6px;
}

.changed {
  background: var(--brand-tint);
}

/* 버전 번호가 0.19.과 2로 나뉘지 않게 한다. 좁으면 표가 옆으로 움직인다. */
.version {
  white-space: nowrap;
}

@media (min-width: 1012px) {
  .version,
  .plan-name {
    font-size: var(--fs-lead);
  }

  tbody th {
    font-size: 22px;
  }
}

.changed .version {
  font-weight: 700;
}

.major {
  font-weight: 600;
  color: var(--review);
}

.left {
  color: var(--block);
}

.where {
  margin-bottom: 6px;
}

.clear {
  color: var(--pass);
}

.environments {
  margin-bottom: 10px;
}

.pick {
  display: grid;
  gap: 12px;
  padding: clamp(16px, 1.8vw, 28px);
  border: 2px solid var(--brand);
  border-radius: 12px;
  background: var(--brand-tint);
}

.pick__title {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 12px;
  font-size: var(--fs-lead);
}

.pick__facts {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.pick__facts li {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 12px;
  border-radius: 6px;
  background: var(--v-bg);
  color: var(--v);
  font-weight: 700;
}

.badge {
  display: inline-block;
  padding: 2px 10px;
  border-radius: 4px;
  background: var(--brand);
  color: var(--on-brand);
  font-size: var(--fs-tag);
  font-weight: 700;
}

.picked {
  border-inline: 2px solid var(--brand);
}

thead .picked {
  border-top: 2px solid var(--brand);
}

tfoot .picked {
  border-bottom: 2px solid var(--brand);
}

/* 좁은 화면: 패키지 이름과 현재 버전을 위에 두고 두 방법을 나란히 놓는다. */
@media (max-width: 767px) {
  table,
  thead,
  tbody,
  tfoot {
    display: block;
  }

  tr {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  thead th:nth-child(-n + 2) {
    display: none;
  }

  th,
  td {
    min-width: 0;
    padding: 10px 8px;
    overflow-wrap: anywhere;
  }

  tbody tr {
    padding-block: 10px;
    border-bottom: 1px solid var(--line-strong);
  }

  tbody th,
  tbody td:not([data-plan]),
  tfoot th {
    grid-column: 1 / -1;
    padding-block: 4px;
    border-bottom: 0;
  }

  tbody td:not([data-plan])::before {
    content: '현재 ';
    color: var(--ink-2);
  }

  tbody td:not([data-plan]) .sub {
    display: inline;
    margin-left: 6px;
  }

  td[data-plan] {
    border-bottom: 0;
  }

  td[data-plan]::before {
    display: block;
    content: attr(data-plan);
    font-size: var(--fs-small);
    color: var(--ink-2);
  }

  /* 칸마다 테두리를 두르면 패키지 사이에서 끊겨 보여 바탕색으로만 구분한다. */
  .picked,
  thead .picked,
  tfoot .picked {
    border: 0;
    background: var(--brand-tint);
  }

  .version {
    white-space: normal;
  }
}
</style>
