<script setup>
import { computed } from 'vue'
import ExternalLink from '@/components/ExternalLink.vue'
import StatusTag from '@/views/packages/StatusTag.vue'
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
  <section class="section stack" aria-labelledby="items-title">
    <h2 id="items-title" class="h2">패키지별 결과</h2>
    <ul>
      <li v-for="item in rows" :key="item.id" class="reason">
        <div class="line">
          <strong>{{ item.package_name || item.raw_line }}</strong>
          <span v-if="item.package_name" class="pkg">{{ item.pinned_version || item.specifier }}</span>
          <StatusTag :tone="SECURITY_STATUS[item.security_status].tone">
            {{ SECURITY_STATUS[item.security_status].text }}
          </StatusTag>
          <span class="small muted">{{ item.line_number }}번째 줄</span>
        </div>
        <p v-if="item.reason" class="small muted">{{ item.reason }}</p>

        <details v-if="item.groups.length">
          <summary>취약점 {{ item.groups.length }}개 보기</summary>
          <ul class="findings">
            <li v-for="group in item.groups" :key="group.id" class="reason">
              <p class="line">
                <StatusTag v-if="SEVERITY[group.severity]" :tone="SEVERITY[group.severity].tone">
                  {{ SEVERITY[group.severity].text }}
                </StatusTag>
                <StatusTag v-else tone="unknown">심각도 미확인</StatusTag>
              </p>
              <p>{{ group.summary || '요약이 제공되지 않은 취약점입니다.' }}</p>
              <p v-if="!group.affected" class="small muted">이 버전에 해당하는지 판정하지 못했습니다.</p>
              <p class="small muted">
                {{ group.fixedVersions.length
                  ? `이 취약점의 수정 버전: ${group.fixedVersions.join(', ')}`
                  : '등록된 수정 버전 없음' }}
              </p>
              <p class="line small">
                <span v-if="group.cves.length">{{ group.cves.join(', ') }}</span>
                <ExternalLink
                  v-for="record in group.records"
                  :key="record.osv_id"
                  :href="`https://osv.dev/vulnerability/${encodeURIComponent(record.osv_id)}`"
                >{{ record.osv_id }}</ExternalLink>
              </p>
            </li>
          </ul>
        </details>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 12px;
}

summary {
  width: fit-content;
  min-height: 44px;
  padding-block: 10px;
  color: var(--brand);
  cursor: pointer;
}

.findings {
  padding-left: 16px;
  border-left: 3px solid var(--line);
}
</style>
