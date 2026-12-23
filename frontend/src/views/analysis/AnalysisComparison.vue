<script setup>
import { computed } from 'vue'
import ExternalLink from '@/components/ExternalLink.vue'
import StatusTag from '@/views/packages/StatusTag.vue'
import { COMPARISON_KINDS, formatTime, versionChange } from './labels'

const props = defineProps({
  comparison: { type: Object, required: true },
  // 이번 분석에서 찾은 취약점 전체 수
  total: { type: Number, required: true },
  // 그중 파일에 없지만 같이 설치되는 패키지의 것
  transitive: { type: Number, default: 0 },
})

const groups = computed(() =>
  COMPARISON_KINDS.map((kind) => ({ ...kind, entries: props.comparison[kind.key] })),
)
// 같은 패키지의 취약점은 한 묶음으로 보여준다.
const found = computed(() =>
  groups.value
    .filter((group) => group.entries.length)
    .map((group) => ({ ...group, packages: byPackage(group.entries) })),
)

// 비교할 수 있는 취약점의 전후 개수. 한쪽에서 확인하지 못한 것은 어느 쪽에도 넣지 않고 따로 적는다.
const before = computed(() => props.comparison.resolved.length + props.comparison.remaining.length)
const after = computed(() => props.comparison.remaining.length + props.comparison.new.length)

function byPackage(entries) {
  const packages = new Map()
  for (const entry of entries) {
    if (!packages.has(entry.package)) packages.set(entry.package, { ...entry, count: 0, records: [] })
    const row = packages.get(entry.package)
    row.count += 1
    row.records.push(...entry.osv_ids)
  }
  return [...packages.values()]
}
</script>

<template>
  <details id="comparison" class="section">
    <summary><span class="h2">지난 분석과 비교</span></summary>
    <div class="stack body">
    <p class="change">
      이번 분석의 취약점 <strong>{{ total }}개</strong>
      <span v-if="transitive" class="small muted">(직접 넣은 패키지 {{ total - transitive }}개, 같이 설치되는 패키지 {{ transitive }}개)</span>
    </p>
    <p v-if="before || after">
      지난 분석 {{ before }}개 → 이번 {{ after }}개<template v-if="comparison.unconfirmed.length">, 비교하지 못한 것은 {{ comparison.unconfirmed.length }}개</template>
    </p>
    <p class="small muted">
      <RouterLink :to="{ name: 'analysis-detail', params: { analysisId: comparison.run_id } }">
        {{ formatTime(comparison.created_at) }} 분석</RouterLink>과 비교했습니다.
    </p>
    <p v-if="!found.length" class="lines muted">
      <span>두 분석에서 비교할 취약점이 없습니다. </span>
      <span>확인하지 못한 패키지는 패키지별 결과에서 볼 수 있습니다. </span>
    </p>
    <details class="more" v-for="group in found" :key="group.key" :open="group.key === 'new'">
      <summary><StatusTag :tone="group.tone">{{ group.text }}</StatusTag> {{ group.entries.length }}개</summary>
      <p class="small muted">{{ group.hint }}</p>
      <ul>
        <li v-for="row in group.packages" :key="row.package" class="reason">
          <p class="line">
            <strong>{{ row.package }}</strong>
            <span class="pkg">{{ versionChange(row) }}</span>
            <span class="small">취약점 {{ row.count }}개</span>
          </p>
          <details class="more">
            <summary>기록 보기</summary>
            <p class="line small">
              <ExternalLink
                v-for="id in row.records"
                :key="id"
                :href="`https://osv.dev/vulnerability/${encodeURIComponent(id)}`"
              >{{ id }}</ExternalLink>
            </p>
          </details>
        </li>
      </ul>
    </details>
    </div>
  </details>
</template>

<style scoped>
summary {
  cursor: pointer;
}

.body {
  margin-top: 12px;
}

.line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 12px;
}

.change {
  font-size: var(--fs-lead);
  font-weight: 700;
}

.change strong {
  font-size: var(--fs-key);
  font-weight: 800;
}

</style>
