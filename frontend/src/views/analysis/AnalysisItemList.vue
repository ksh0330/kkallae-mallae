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
  // 파일에 없지만 같이 설치되는 패키지
  transitive: { type: Array, default: () => [] },
  // 함께 분석한 파일 [{dependency_file, name, format}]
  files: { type: Array, default: () => [] },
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

// 어느 파일의 몇 번째 줄인지. 다른 형식에서 바꾼 파일은 줄 번호가 올린 파일과 달라 파일 이름만 쓴다.
function sourceText({ source, line_number: line }) {
  if (!source) return props.showLines && line ? `파일 ${line}번째 줄` : ''
  const file = props.files.find(({ dependency_file: id }) => id === source.dependency_file)
  const name = props.files.length > 1 ? source.name : ''
  if (file?.format) return name
  return `${name || '파일'} ${source.line_number}번째 줄`
}

const installedOnly = () => {
  const direct = new Set(props.items.map((item) => item.normalized_name))
  return props.transitive.filter((entry) => !direct.has(entry.package)).map((entry) => ({
    id: `transitive-${entry.package}-${entry.version}`,
    package_name: entry.package,
    normalized_name: entry.package,
    pinned_version: entry.version,
    status: entry.security_status,
    tag: SECURITY_STATUS[entry.security_status],
    groups: groupFindings(entry.findings),
    installed: [],
    transitive: true,
  }))
}

// 같은 패키지를 여러 곳에 같은 버전으로 적었으면 한 줄로 묶고 적은 곳을 모두 쓴다.
const rows = computed(() => {
  const merged = new Map()
  const described = [...props.items.map(describe), ...installedOnly()]
  described.sort((a, b) => ORDER.indexOf(a.status) - ORDER.indexOf(b.status) || (a.line_number ?? 1e9) - (b.line_number ?? 1e9))
  for (const row of described) {
    const key = row.normalized_name ? `${row.normalized_name}|${row.pinned_version || row.specifier}|${row.status}` : row.id
    if (!merged.has(key)) merged.set(key, { ...row, sources: [] })
    const source = row.transitive ? '' : sourceText(row)
    if (source) merged.get(key).sources.push(source)
  }
  return [...merged.values()]
})

const packages = (list) => new Set(list.map((row) => row.normalized_name || row.id)).size

// 확인할 것이 있는 패키지를 먼저 펼쳐 보여주고, 알려진 취약점을 찾지 못한 패키지는 접는다. 그것뿐이면 접지 않는다.
// 한 곳에서라도 확인할 것이 있는 패키지는 접지 않는다. 그래야 위 막대의 개수와 맞는다.
const parts = computed(() => {
  const noted = new Set(rows.value.filter(({ status }) => status !== 'no_known_vulnerabilities').map((row) => row.normalized_name || row.id))
  const clear = rows.value.filter((row) => !noted.has(row.normalized_name || row.id))
  const others = rows.value.filter((row) => noted.has(row.normalized_name || row.id))
  if (!others.length || !clear.length) return [{ key: 'all', rows: rows.value }]
  return [{ key: 'others', rows: others }, { key: 'clear', rows: clear, count: packages(clear), folded: true }]
})
</script>

<template>
  <section id="items" class="section stack" aria-labelledby="items-title">
    <h3 id="items-title" class="h2">패키지별 결과</h3>
    <component :is="part.folded ? 'details' : 'div'" v-for="part in parts" :key="part.key" :class="{ more: part.folded }">
      <summary v-if="part.folded">알려진 취약점이 없는 패키지 {{ part.count }}개 보기</summary>
      <ul>
        <li v-for="item in part.rows" :key="item.id" class="reason">
          <div class="line">
            <strong class="name">{{ item.package_name || item.raw_line }}</strong>
            <span v-if="item.package_name" class="pkg">{{ item.pinned_version || item.specifier }}</span>
            <StatusTag :tone="item.tag.tone">{{ item.tag.text }}</StatusTag>
            <span v-if="item.transitive" class="small muted">파일에 없지만 함께 설치됨</span>
            <template v-else><span v-for="source in item.sources" :key="source" class="small muted">{{ source }}</span></template>
          </div>
          <p v-if="plainSummary(item.normalized_name)" class="small">{{ plainSummary(item.normalized_name) }}</p>
          <p v-if="item.reason" class="small muted"><SentenceLines :text="item.reason" /></p>
          <p v-if="item.stored_checked_at" class="small">
            <strong>{{ formatTime(item.stored_checked_at) }}에 저장해 둔 자료입니다.</strong> 최신 정보는 확인하지 못했습니다.
          </p>
          <template v-if="item.installed.length">
            <template v-for="entry in item.installed" :key="entry.version">
              <p class="small installed"><strong>{{ installedCheck(entry) }}</strong></p>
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
                    ? `이 취약점이 수정된 버전: ${group.fixedVersions.join(', ')}`
                    : '수정된 버전이 아직 없습니다' }}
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

.installed {
  white-space: pre-line;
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
