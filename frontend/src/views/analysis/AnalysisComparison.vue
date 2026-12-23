<script setup>
import { computed } from 'vue'
import ExternalLink from '@/components/ExternalLink.vue'
import StatusTag from '@/views/packages/StatusTag.vue'
import { COMPARISON_KINDS, formatTime, versionChange } from './labels'

const props = defineProps({
  comparison: { type: Object, required: true },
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
  <section id="comparison" class="section stack" aria-labelledby="comparison-title">
    <h2 id="comparison-title" class="h2">이전 분석과 비교</h2>
    <p v-if="before || after" class="change">
      알려진 취약점 <strong>{{ before }}개 → {{ after }}개</strong>
    </p>
    <p class="small muted">
      <RouterLink :to="{ name: 'analysis-detail', params: { analysisId: comparison.run_id } }">
        {{ formatTime(comparison.created_at) }} 분석</RouterLink>과 비교했습니다.
    </p>
    <p v-if="!found.length" class="lines muted">
      <span>두 분석에서 비교할 취약점 기록이 없습니다. </span>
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
  </section>
</template>

<style scoped>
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
