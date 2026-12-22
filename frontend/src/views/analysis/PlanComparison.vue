<script setup>
import { computed, ref } from 'vue'
import { PLAN_STATUS, PLATFORM, STRATEGY } from './labels'

const props = defineProps({
  plans: { type: Array, required: true },
  items: { type: Array, required: true },
})

const copyState = ref({})

const advisoryCount = (plan, name) =>
  plan.remaining
    .filter((entry) => entry.package === name && entry.judgement === 'affected')
    .reduce((total, entry) => total + entry.evidence_ids.length, 0)
const unclearCount = (plan, name) =>
  plan.remaining
    .filter((entry) => entry.package === name && entry.judgement === 'unknown')
    .reduce((total, entry) => total + entry.evidence_ids.length, 0)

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
      const changes = props.plans.map((plan) => plan.changes.find((change) => change.package === name))
      const kept = props.plans.map((plan) => plan.remaining.find((entry) => entry.package === name)?.version)
      const from =
        changes.find(Boolean)?.from || item?.pinned_version || kept.find(Boolean) || ''
      return {
        name,
        direct: Boolean(item),
        from,
        currentCount: item?.pinned_version
          ? item.findings.filter((finding) => finding.judgement === 'affected').length
          : null,
        cells: props.plans.map((plan, index) => ({
          strategy: plan.strategy,
          version: changes[index]?.to || from,
          changed: Boolean(changes[index]),
          major: Boolean(changes[index]?.major),
          count: advisoryCount(plan, name),
          unclear: unclearCount(plan, name),
          confirmed: plan.status === 'resolved',
        })),
      }
    })
    .sort((a, b) => Number(b.direct) - Number(a.direct) || a.name.localeCompare(b.name))
})

const usable = (plan) => plan.environments.every((environment) => environment.status === 'resolved')

async function copyChanges(plan) {
  const text = plan.changes.map((change) => `${change.package}==${change.to}`).join('\n')
  try {
    await navigator.clipboard.writeText(text)
    copyState.value = { [plan.strategy]: '복사했습니다' }
  } catch {
    copyState.value = { [plan.strategy]: '복사하지 못했습니다' }
  }
}
</script>

<template>
  <section class="page-card" aria-labelledby="plans-title">
    <h2 id="plans-title">버전 변경 두 가지 안</h2>
    <p class="note">
      팀 환경에서 함께 설치되는 조합을 계산한 후보입니다. 코드가 그대로 동작하는지는 테스트로 확인하세요.
    </p>

    <div class="table-scroll" tabindex="0" role="region" aria-labelledby="plans-title">
      <table>
        <thead>
          <tr>
            <th scope="col">패키지</th>
            <th scope="col">현재</th>
            <th v-for="plan in plans" :key="plan.strategy" scope="col">
              <span class="plan-name">{{ STRATEGY[plan.strategy].title }}</span>
              <span class="plan-hint">{{ STRATEGY[plan.strategy].hint }}</span>
              <span class="badge" :class="`badge-${PLAN_STATUS[plan.status].tone}`">
                {{ PLAN_STATUS[plan.status].text }}
              </span>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in rows" :key="row.name">
            <th scope="row">
              {{ row.name }}
              <span v-if="!row.direct" class="sub">간접 의존성</span>
            </th>
            <td>
              <span class="version">{{ row.from }}</span>
              <span v-if="row.currentCount !== null" class="sub">권고 {{ row.currentCount }}건</span>
            </td>
            <td v-for="cell in row.cells" :key="cell.strategy" :class="{ changed: cell.changed }">
              <span class="version">{{ cell.version }}</span>
              <span v-if="cell.major" class="major">주 버전 변경</span>
              <span v-if="cell.count" class="sub left">권고 {{ cell.count }}건 남음</span>
              <span v-else-if="cell.confirmed && !cell.unclear" class="sub clear">남은 권고 없음</span>
              <span v-else-if="!cell.unclear" class="sub">확인하지 못함</span>
              <span v-if="cell.unclear" class="sub left">판정하지 못한 권고 {{ cell.unclear }}건</span>
            </td>
          </tr>
          <tr v-if="!rows.length">
            <td :colspan="plans.length + 2" class="empty">
              {{ plans.every((plan) => plan.status === 'resolved')
                ? '바꿀 버전이나 남은 권고가 없습니다.' : '조합을 확인하지 못해 비교할 버전이 없습니다.' }}
            </td>
          </tr>
        </tbody>
        <tfoot>
          <tr>
            <th scope="row" colspan="2">팀 환경별 계산 결과</th>
            <td v-for="plan in plans" :key="plan.strategy">
              <ul class="environments">
                <li v-for="env in plan.environments" :key="env.platform + env.python_version">
                  {{ PLATFORM[env.platform] || env.platform }}, Python {{ env.python_version }}:
                  {{ PLAN_STATUS[env.status].text }}
                </li>
              </ul>
              <button v-if="plan.changes.length && usable(plan)" type="button" @click="copyChanges(plan)">
                바뀐 버전 복사
              </button>
              <span class="sub" role="status">{{ copyState[plan.strategy] }}</span>
            </td>
          </tr>
        </tfoot>
      </table>
    </div>
    <p class="note">권고 수는 OSV 등록 건수이며, 같은 취약점이 출처별로 두 번 등록된 경우도 각각 셉니다.</p>
  </section>
</template>

<style scoped>
h2 {
  margin: 0 0 0.25rem;
  font-size: 1.2rem;
}

.note {
  margin: 0 0 1rem;
  color: var(--color-text-muted);
  font-size: 0.9rem;
}

.table-scroll {
  overflow-x: auto;
  margin-bottom: 0.75rem;
}

.table-scroll:focus-visible,
button:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

table {
  width: 100%;
  min-width: 40rem;
  border-collapse: collapse;
  font-variant-numeric: tabular-nums;
}

th,
td {
  padding: 0.75rem;
  text-align: left;
  vertical-align: top;
  border-bottom: 1px solid var(--color-border);
}

thead th {
  vertical-align: bottom;
  border-bottom: 2px solid var(--color-text);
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
.sub {
  font-size: 0.82rem;
  font-weight: 400;
  color: var(--color-text-muted);
}

.plan-hint {
  margin-bottom: 0.4rem;
}

.version {
  font-size: 1.05rem;
}

.changed {
  background: #eff6ff;
}

.changed .version {
  font-weight: 700;
}

.major {
  font-size: 0.82rem;
  font-weight: 600;
  color: var(--color-warning);
}

.left {
  color: var(--color-danger);
}

.clear {
  color: var(--color-success);
}

.empty {
  padding: 1.5rem 0.75rem;
  color: var(--color-text-muted);
}

.environments {
  margin: 0 0 0.6rem;
  padding: 0;
  list-style: none;
  font-size: 0.88rem;
}

button {
  padding: 0.4rem 0.8rem;
  border: 1px solid var(--color-primary);
  border-radius: var(--radius-md);
  background: var(--color-surface);
  color: var(--color-primary);
  font: inherit;
  font-size: 0.88rem;
  cursor: pointer;
}
</style>
