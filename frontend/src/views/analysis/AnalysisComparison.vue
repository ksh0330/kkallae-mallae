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
  <section class="section stack" aria-labelledby="comparison-title">
    <h2 id="comparison-title" class="h2">이전 분석과 비교</h2>
    <p class="small muted">
      <RouterLink :to="{ name: 'analysis-detail', params: { analysisId: comparison.run_id } }">
        {{ formatTime(comparison.created_at) }} 분석</RouterLink>과 비교했습니다.
    </p>
    <ul class="counts">
      <li v-for="group in groups" :key="group.key">
        <StatusTag :tone="group.tone">{{ group.text }}</StatusTag>
        <strong class="number">{{ group.entries.length }}개</strong>
      </li>
    </ul>
    <p v-if="!found.length" class="lines muted">
      <span>두 분석에서 비교할 취약점 기록이 없습니다. </span>
      <span>확인하지 못한 패키지는 아래 패키지별 결과에서 볼 수 있습니다. </span>
    </p>
    <details class="more" v-for="group in found" :key="group.key" :open="group.key !== 'remaining'">
      <summary>{{ group.text }} {{ group.entries.length }}개</summary>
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
.line,
.counts {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 12px;
}

.counts {
  gap: 8px 24px;
}

.number {
  font-size: var(--fs-key);
  line-height: 1.3;
}

.counts li {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
</style>
