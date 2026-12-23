<script setup>
import { computed } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import ExternalLink from '@/components/ExternalLink.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import StatusTag from '@/views/packages/StatusTag.vue'
import { plainSummary } from '@/views/packages/plainNames'
import {
  SECURITY_STATUS, SEVERITY, groupFindings, installedCheck, itemReason, itemStatus, countAdvisories, formatTime } from './labels'

const props = defineProps({
  items: { type: Array, required: true },
  unpinned: { type: Array, default: () => [] },
  // 다른 형식에서 바꾼 파일이면 줄 번호가 올린 파일과 달라 보여주지 않는다.
  showLines: { type: Boolean, default: true },
  // 확인하지 못한 항목에서 AI 설명으로 잇는 링크의 문구. 쓸 수 있는 기능이 없으면 비어 있다.
  unknownHelp: { type: String, default: '' },
})

// 버전을 고정하지 않은 줄은 지금 설치되는 버전으로 확인한 결과를 보여준다.
function describe(item) {
  const installed = props.unpinned.filter((entry) => entry.line_number === item.line_number)
  const status = itemStatus(item, props.unpinned)
  return {
    ...item, installed, status,
    tag: SECURITY_STATUS[status],
    help: !installed.length && ['unknown', 'not_evaluated'].includes(status) ? props.unknownHelp : '',
    groups: groupFindings(item.findings),
    reason: installed.length ? '' : itemReason(item),
  }
}

const ORDER = ['affected', 'unknown', 'not_evaluated', 'unpinned', 'no_known_vulnerabilities']

const rows = computed(() =>
  props.items
    .map(describe)
    .sort(
      (a, b) =>
        ORDER.indexOf(a.status) - ORDER.indexOf(b.status) || a.line_number - b.line_number,
    ),
)
// 확인할 것이 있는 패키지를 먼저 펼쳐 보여주고, 알려진 취약점을 찾지 못한 패키지는 접는다. 그것뿐이면 접지 않는다.
const parts = computed(() => {
  const clear = rows.value.filter(({ status }) => status === 'no_known_vulnerabilities')
  const others = rows.value.filter(({ status }) => status !== 'no_known_vulnerabilities')
  if (!others.length || !clear.length) return [{ key: 'all', rows: rows.value }]
  return [{ key: 'others', rows: others }, { key: 'clear', rows: clear, folded: true }]
})
</script>

<template>
  <section id="items" class="section stack" aria-labelledby="items-title">
    <h3 id="items-title" class="h2">패키지별 결과</h3>
    <component :is="part.folded ? 'details' : 'div'" v-for="part in parts" :key="part.key" :class="{ more: part.folded }">
      <summary v-if="part.folded">알려진 취약점 미발견 {{ part.rows.length }}개 보기</summary>
      <ul>
        <li v-for="item in part.rows" :key="item.id" class="reason">
          <div class="line">
            <strong class="name">{{ item.package_name || item.raw_line }}</strong>
            <span v-if="item.package_name" class="pkg">{{ item.pinned_version || item.specifier }}</span>
            <StatusTag :tone="item.tag.tone">{{ item.tag.text }}</StatusTag>
            <span v-if="showLines" class="small muted">파일 {{ item.line_number }}번째 줄</span>
          </div>
          <p v-if="plainSummary(item.normalized_name)" class="small">{{ plainSummary(item.normalized_name) }}</p>
          <p v-if="item.reason" class="small muted"><SentenceLines :text="item.reason" /></p>
          <p v-if="item.stored_checked_at" class="small">
            <strong>{{ formatTime(item.stored_checked_at) }}에 저장해 둔 자료예요.</strong> 최신 확인은 못 했어요.
          </p>
          <template v-if="item.installed.length">
            <template v-for="entry in item.installed" :key="entry.version">
              <p class="small"><strong>{{ installedCheck(entry) }}</strong></p>
              <details v-if="entry.evidence_ids.length" class="more">
                <summary>취약점 {{ countAdvisories(null, entry.evidence_ids) }}개 보기</summary>
                <p class="line small">
                  <ExternalLink
                    v-for="id in entry.evidence_ids"
                    :key="id"
                    :href="`https://osv.dev/vulnerability/${encodeURIComponent(id)}`"
                  >{{ id }}</ExternalLink>
                </p>
              </details>
            </template>
          </template>
          <p v-if="item.help"><RouterLink class="help" :to="{ hash: '#pins' }"><AppIcon name="spark" :size="18" />{{ item.help }}</RouterLink></p>

          <details v-if="item.groups.length" class="more">
            <summary>취약점 {{ item.groups.length }}개 보기</summary>
            <ul class="findings">
              <li v-for="group in item.groups" :key="group.id" class="reason">
                <p class="line">
                  <StatusTag v-if="SEVERITY[group.severity]" :tone="SEVERITY[group.severity].tone">
                    {{ SEVERITY[group.severity].text }}
                  </StatusTag>
                  <StatusTag v-else tone="unknown">심각도 정보 없음</StatusTag>
                </p>
                <p>{{ group.summary || '요약이 제공되지 않은 취약점입니다.' }}</p>
                <p v-if="!group.affected" class="small muted">지금 쓰는 버전이 이 취약점에 해당하는지 확인하지 못했습니다.</p>
                <p class="small muted">
                  {{ group.fixedVersions.length
                    ? `이 취약점을 고친 버전: ${group.fixedVersions.join(', ')}`
                    : '고친 버전이 등록되지 않음' }}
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
    </component>
  </section>
</template>

<style scoped>
.line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 12px;
}

.help {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 44px;
}

.name {
  font-size: max(var(--fs-body), var(--fs-name) - 2px);
}

.findings {
  padding-left: 16px;
  border-left: 3px solid var(--line);
}
</style>
