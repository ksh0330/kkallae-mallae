<script setup>
import { computed } from 'vue'
import { SECURITY_STATUS, SEVERITY, groupFindings, itemReason } from './labels'

const props = defineProps({
  items: { type: Array, required: true },
})

const ORDER = ['affected', 'unknown', 'not_evaluated', 'no_known_vulnerabilities']

const rows = computed(() =>
  props.items
    .map((item) => ({ ...item, groups: groupFindings(item.findings), reason: itemReason(item) }))
    .sort(
      (a, b) =>
        ORDER.indexOf(a.security_status) - ORDER.indexOf(b.security_status) || a.line_number - b.line_number,
    ),
)
</script>

<template>
  <section class="page-card" aria-labelledby="items-title">
    <h2 id="items-title">패키지별 결과</h2>
    <ul class="items">
      <li v-for="item in rows" :key="item.id">
        <div class="item-head">
          <strong>{{ item.package_name || item.raw_line }}</strong>
          <span v-if="item.package_name">{{ item.pinned_version || item.specifier }}</span>
          <span class="badge" :class="`badge-${SECURITY_STATUS[item.security_status].tone}`">
            {{ SECURITY_STATUS[item.security_status].text }}
          </span>
          <span class="line">{{ item.line_number }}번째 줄</span>
        </div>
        <p v-if="item.reason" class="reason">{{ item.reason }}</p>

        <details v-if="item.groups.length">
          <summary>취약점 {{ item.groups.length }}개 보기</summary>
          <ul class="findings">
            <li v-for="group in item.groups" :key="group.id">
              <p class="finding-title">
                <span v-if="SEVERITY[group.severity]" class="badge" :class="`badge-${SEVERITY[group.severity].tone}`">
                  {{ SEVERITY[group.severity].text }}
                </span>
                <span v-else class="badge">심각도 미확인</span>
                {{ group.summary || '요약이 제공되지 않은 권고입니다.' }}
              </p>
              <p v-if="!group.affected" class="reason">이 버전에 해당하는지 판정하지 못했습니다.</p>
              <p class="finding-meta">
                <template v-if="group.fixedVersions.length">
                  이 취약점의 수정 버전: {{ group.fixedVersions.join(', ') }}
                </template>
                <template v-else>등록된 수정 버전 없음</template>
              </p>
              <p class="finding-meta">
                <span v-if="group.cves.length">{{ group.cves.join(', ') }}</span>
                <a
                  v-for="record in group.records"
                  :key="record.osv_id"
                  :href="`https://osv.dev/vulnerability/${encodeURIComponent(record.osv_id)}`"
                  target="_blank"
                  rel="noopener noreferrer"
                >{{ record.osv_id }}</a>
              </p>
            </li>
          </ul>
        </details>
      </li>
    </ul>
  </section>
</template>

<style scoped>
h2 {
  margin: 0 0 0.5rem;
  font-size: 1.2rem;
}

.items,
.findings {
  margin: 0;
  padding: 0;
  list-style: none;
}

.items > li {
  padding: 0.9rem 0;
  border-top: 1px solid var(--color-border);
}

.item-head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 0.35rem 0.75rem;
  overflow-wrap: anywhere;
}

.line {
  margin-left: auto;
  font-size: 0.82rem;
  color: var(--color-text-muted);
}

.reason,
.finding-meta {
  margin: 0.25rem 0 0;
  font-size: 0.88rem;
  color: var(--color-text-muted);
}

summary {
  width: fit-content;
  margin-top: 0.4rem;
  color: var(--color-primary);
  font-size: 0.92rem;
  cursor: pointer;
}

summary:focus-visible {
  outline: 2px solid var(--color-primary);
  outline-offset: 2px;
}

.findings > li {
  padding: 0.75rem 0 0.75rem 1rem;
  border-left: 3px solid var(--color-border);
}

.findings {
  margin-top: 0.6rem;
}

.finding-title {
  margin: 0;
  max-width: 75ch;
}

.finding-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 0.75rem;
  overflow-wrap: anywhere;
}
</style>
