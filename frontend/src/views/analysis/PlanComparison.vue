<script setup>
import { computed } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import { showToast } from '@/composables/useToast'
import StatusTag from '@/views/packages/StatusTag.vue'
import { plainSummary } from '@/views/packages/plainNames'
import { PLAN_STATUS, PLATFORM, STRATEGY, currentAdvisories, planAdvisories } from './labels'

const props = defineProps({
  plans: { type: Array, required: true },
  items: { type: Array, required: true },
})

const unclearCount = (plan, name) =>
  plan.remaining
    .filter((entry) => entry.package === name && entry.judgement === 'unknown')
    .reduce((total, entry) => total + entry.evidence_ids.length, 0)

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

// 환경마다 버전이 다르면 pip가 맞는 줄만 쓰도록 조건을 붙인다.
const SYS_PLATFORM = { windows: 'win32', macos: 'darwin', linux: 'linux' }
const pinLine = ({ package: name, to, environments }) => {
  const marker = environments
    ?.map((env) => `(sys_platform == "${SYS_PLATFORM[env.platform]}" and python_full_version == "${env.python_version}")`)
    .join(' or ')
  return `${name}==${to}${marker ? ` ; ${marker}` : ''}`
}

// 어느 안에서든 버전이 바뀌거나 취약점이 남는 패키지만 비교한다.
const rows = computed(() => {
  const current = new Map(props.items.map((item) => [item.normalized_name, item]))
  const names = new Set(
    props.plans.flatMap((plan) => [
      ...plan.changes.map((change) => change.package),
      ...plan.remaining.map((entry) => entry.package),
    ]),
  )
  return [...names]
    .map((name) => {
      const item = current.get(name)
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
        current: currentAdvisories(item),
        cells: props.plans.map((plan, index) => ({
          strategy: plan.strategy,
          versions: versionsOf(plan, changes[index], from),
          changed: changes[index].length > 0,
          major: changes[index].some((change) => change.major),
          count: planAdvisories(plan, name),
          unclear: unclearCount(plan, name),
          confirmed: plan.status === 'resolved',
        })),
      }
    })
    .sort((a, b) => Number(b.direct) - Number(a.direct) || a.name.localeCompare(b.name))
})

const usable = (plan) => plan.environments.every((environment) => environment.status === 'resolved')

async function copyChanges(plan) {
  const text = plan.changes.map(pinLine).join('\n')
  try {
    await navigator.clipboard.writeText(text)
    showToast('바뀐 버전을 복사했습니다.')
  } catch {
    showToast('복사하지 못했습니다.', { failed: true })
  }
}
</script>

<template>
  <section id="plans" class="section stack" aria-labelledby="plans-title">
    <h2 id="plans-title" class="h2">버전 변경 두 가지 안</h2>
    <p class="lines small muted">
      <span>취약점을 줄이려면 버전을 어떻게 바꿀지 계산한 두 가지 후보입니다. </span>
      <span>실제로 설치해 본 결과는 아닙니다. </span>
      <span>코드가 그대로 동작하는지는 테스트로 확인하세요. </span>
    </p>
    <p class="swipe small muted">표를 옆으로 밀면 두 가지 안을 모두 볼 수 있습니다.</p>

    <div class="table-scroll" tabindex="0" role="region" aria-labelledby="plans-title">
      <table>
        <thead>
          <tr>
            <th scope="col">패키지</th>
            <th scope="col">현재</th>
            <th v-for="plan in plans" :key="plan.strategy" scope="col">
              <span class="plan-name">{{ STRATEGY[plan.strategy].title }}</span>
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
              <span v-if="!row.direct" class="sub">파일에 없지만 같이 설치됨</span>
            </th>
            <td>
              <span class="version">{{ row.from }}</span>
              <span v-if="row.current" class="sub">{{ row.current }}</span>
            </td>
            <td v-for="cell in row.cells" :key="cell.strategy" :class="{ changed: cell.changed }">
              <template v-for="item in cell.versions" :key="item.version + item.where">
                <span class="version">{{ item.version }}</span>
                <span v-if="item.where" class="sub where">{{ item.where }}</span>
              </template>
              <span v-if="cell.major" class="major">맨 앞 숫자 바뀜(주 버전)</span>
              <span v-if="cell.count" class="sub left">취약점 기록 {{ cell.count }}건 남음</span>
              <span v-else-if="cell.confirmed && !cell.unclear" class="sub clear">남은 취약점 기록 없음</span>
              <span v-else-if="!cell.unclear" class="sub">확인하지 못함</span>
              <span v-if="cell.unclear" class="sub left">해당하는지 모르는 기록 {{ cell.unclear }}건</span>
            </td>
          </tr>
          <tr v-if="!rows.length">
            <td :colspan="plans.length + 2" class="empty">
              {{ plans.every((plan) => plan.status === 'resolved')
                ? '바꿀 버전이나 남은 취약점 기록이 없습니다.' : '조합을 확인하지 못해 비교할 버전이 없습니다.' }}
            </td>
          </tr>
        </tbody>
        <tfoot>
          <tr>
            <th scope="row" colspan="2">운영체제와 Python별 결과</th>
            <td v-for="plan in plans" :key="plan.strategy">
              <ul class="environments">
                <li v-for="env in plan.environments" :key="env.platform + env.python_version">
                  {{ PLATFORM[env.platform] || env.platform }}, Python {{ env.python_version }}:
                  {{ PLAN_STATUS[env.status].text }}
                </li>
              </ul>
              <button v-if="plan.changes.length && usable(plan)" class="btn" type="button" @click="copyChanges(plan)">
                <AppIcon name="copy" />바뀐 버전 복사
              </button>
            </td>
          </tr>
        </tfoot>
      </table>
    </div>
    <details class="more small">
      <summary>계산 방법과 기록 수 설명</summary>
      <p class="lines muted">
        <span>팀이 쓰는 운영체제와 Python에서 같이 설치되는 버전을 계산했습니다. </span>
        <span>기록 수는 공개 취약점 목록(OSV)에 등록된 건수입니다. </span>
        <span>같은 취약점이 두 곳에서 등록되면 2건으로 셉니다. </span>
      </p>
    </details>
  </section>
</template>

<style scoped>
.table-scroll {
  overflow-x: auto;
}

table {
  width: 100%;
  min-width: 40rem;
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

.empty {
  padding-block: 24px;
  color: var(--ink-2);
}

.environments {
  margin-bottom: 10px;
}

@media (min-width: 768px) {
  .swipe {
    display: none;
  }
}
</style>
