// 분석 API의 상태 값을 화면 문구로 바꾼다. 조회 실패와 '취약점 없음'을 같은 문구로 쓰지 않는다.
export const RUN_STATUS = {
  completed: { text: '분석 완료', tone: 'pass' },
  partial: { text: '미확인 있음', tone: 'unknown' },
  failed: { text: '분석 실패', tone: 'block' },
  pending: { text: '대기 중', tone: 'unknown' },
}

// 분석하는 동안 보여줄, 서버가 하는 일
export const ANALYSIS_STEPS = [
  '의존성 파일에서 패키지와 버전 읽기',
  '공개 취약점 목록(OSV)에서 찾아보기',
  '팀 환경에 같이 설치되는 버전 조합 계산하기',
]

export const SECURITY_STATUS = {
  affected: { text: '취약점 발견', tone: 'block' },
  unknown: { text: '미확인', tone: 'unknown' },
  not_evaluated: { text: '조회하지 않음', tone: 'unknown' },
  // 지금 설치되는 버전에서는 찾지 못했지만 버전이 바뀔 수 있어 통과로 보여주지 않는다.
  unpinned: { text: '버전 미고정', tone: 'review' },
  no_known_vulnerabilities: { text: '알려진 취약점 미발견', tone: 'pass' },
}

export const PLAN_STATUS = {
  resolved: { text: '같이 설치 가능', tone: 'pass' },
  conflict: { text: '맞는 조합 없음', tone: 'block' },
  unknown: { text: '확인하지 못함', tone: 'unknown' },
}

export const STRATEGY = {
  keep_major: { title: '주 버전 유지', hint: '파일에 적은 패키지는 버전 맨 앞 숫자를 그대로 유지합니다. 코드를 적게 고치고 싶을 때 알맞습니다.' },
  resolve_all: { title: '취약점 최소화', hint: '버전 맨 앞 숫자가 바뀌는 것도 허용합니다. 사용법이 달라질 수 있습니다.' },
}

export const PLATFORM = { windows: 'Windows', macos: 'macOS', linux: 'Linux' }

export const SEVERITY = {
  CRITICAL: { text: '심각', tone: 'block' },
  HIGH: { text: '높음', tone: 'block' },
  MODERATE: { text: '보통', tone: 'review' },
  LOW: { text: '낮음', tone: 'review' },
}
const SEVERITY_ORDER = ['CRITICAL', 'HIGH', 'MODERATE', 'LOW', '']

const INPUT_REASON = {
  version_not_pinned: '버전이 정해지지 않아 조회하지 않았습니다. requests==2.32.3처럼 ==로 버전을 정하면 확인할 수 있습니다.',
  unsupported: '설치 옵션, 인터넷 주소, 내 컴퓨터의 폴더로 적은 줄은 분석하지 않습니다.',
  parse_error: '읽을 수 없는 줄입니다. requests==2.32.3 같은 형식인지 확인하세요.',
}

const ERROR_REASON = {
  package_not_found: '공개 저장소 PyPI에 없는 패키지입니다. 이름을 확인하세요.',
  version_not_found: 'PyPI에 없는 버전입니다. 버전을 확인하세요.',
  pypi_check_failed: 'PyPI 조회에 실패했습니다. 잠시 후 다시 분석하세요.',
  osv_timeout: '취약점 조회 시간이 너무 오래 걸렸습니다. 잠시 후 다시 분석하세요.',
  osv_failed: '취약점 조회에 실패했습니다. 잠시 후 다시 분석하세요.',
}

export const RUN_ERROR = {
  no_requirements: '파일에 분석할 패키지가 없습니다.',
  too_many_lines: '100줄 이하의 파일만 분석할 수 있습니다.',
  file_too_large: '100KB 이하의 파일만 분석할 수 있습니다.',
}

export function itemReason(item) {
  return INPUT_REASON[item.input_status] || ERROR_REASON[item.error_code] || ''
}

// 현재 버전의 취약점과 기록 수. 같은 취약점이 여러 곳에 등록되면 취약점 1개에 기록이 여러 건이다.
// 바꿀 버전에 남는 것은 기록 번호만 알 수 있어 기록 수로 비교한다. 조회나 판정이 끝나지 않았으면 0건이라고 쓰지 않는다. 버전이 고정되지 않았으면 빈 문자열.
export function currentAdvisories(item) {
  if (!item?.pinned_version) return ''
  const affected = item.findings.filter((finding) => finding.judgement === 'affected')
  const count = affected.length
  const text = `취약점 ${new Set(affected.map((finding) => finding.group_id)).size}개`
  const incomplete =
    item.query_status !== 'success' || item.findings.some((finding) => finding.judgement === 'unknown')
  if (!incomplete) return text
  return count ? `${text}, 일부 미확인` : '미확인'
}

export function runErrorMessage(code) {
  return RUN_ERROR[code] || '파일을 분석하지 못했습니다.'
}

// 분석 요약을 화면에 보여줄 개수로 바꾼다. 버전을 고정하지 않은 줄은 not_evaluated에도 들어 있어 확인을 마친 만큼 뺀다.
// summary.unpinned가 없는 응답이면 나눌 수 없으므로 미확인과 버전 미고정을 함께 적는다.
export function countSummary({
  affected, unknown, not_evaluated: skipped, no_known_vulnerabilities: clear, unpinned, transitive,
}) {
  const checked = unpinned ? unpinned.affected + unpinned.no_known_vulnerabilities : 0
  const installedOnly = transitive?.affected ?? 0
  return {
    // 파일에 적은 것과 같이 설치되는 것을 합친 수. 나눠 보여줄 때는 transitive를 뺀다.
    affected: affected + (unpinned?.affected ?? 0) + installedOnly,
    transitive: installedOnly,
    unconfirmed: unknown + skipped - checked,
    unpinnedClear: unpinned?.no_known_vulnerabilities ?? 0,
    clear,
    checked,
    label: skipped && !unpinned ? '미확인 또는 버전 미고정' : '미확인',
    // 나눌 수 없으면 버전 미고정 줄에 취약점이 있을 수 있다.
    mayHideAffected: skipped > 0 && !unpinned,
  }
}

export function listStatus({ status, summary }) {
  if (status !== 'partial' && status !== 'completed') return RUN_STATUS[status] ?? { text: status, tone: 'unknown' }
  const { affected, transitive, unconfirmed, checked, label } = countSummary(summary)
  if (affected) {
    const note = transitive ? ` (같이 설치 ${transitive}개 포함)` : ''
    return { text: `취약한 패키지 ${affected}개${note}`, tone: 'block' }
  }
  if (status === 'completed') return SECURITY_STATUS.no_known_vulnerabilities
  if (unconfirmed) return { text: `${label} ${unconfirmed}개`, tone: 'unknown' }
  return checked ? { text: `버전 미고정 ${checked}개`, tone: 'review' } : RUN_STATUS.partial
}

// 취약점 ID 목록을 개수로 센다. 같은 취약점이 GHSA와 PYSEC에 따로 올라 있으면 하나로 센다.
export function countAdvisories(item, ids) {
  const groups = new Map((item?.findings ?? []).map((finding) => [finding.osv_id, finding.group_id]))
  if (ids.every((id) => groups.has(id))) return new Set(ids.map((id) => groups.get(id))).size
  const main = ids.filter((id) => !id.startsWith('PYSEC-')).length
  return Math.max(main, ids.length - main)
}

export const COMPARISON_KINDS = [
  { key: 'new', text: '새로 생김', tone: 'block', hint: '이전 분석에는 없던 취약점입니다.' },
  { key: 'resolved', text: '해결', tone: 'pass', hint: '이전 분석에는 있었고 이번에는 없는 취약점입니다.' },
  { key: 'remaining', text: '미해결', tone: 'review', hint: '두 분석에 모두 있는 취약점입니다.' },
  { key: 'unconfirmed', text: '확인 불가', tone: 'unknown', hint: '한쪽에서 확인하지 못해 해결됐는지 알 수 없습니다.' },
]

export function versionChange({ previous_version: before, version: after, removed, transitive }) {
  if (removed && transitive) return `${before} → 설치 안 됨`
  if (removed) return `${before || '버전 미정'} → 파일에서 뺌`
  if (!before || before === after) return after
  return `${before} → ${after || '버전 미정'}`
}

// 버전을 고정하지 않은 줄을 지금 설치되는 버전으로 확인한 결과(run.unpinned)를 한 줄로 줄인다.
export function installedCheck({ version, security_status: status, evidence_ids: ids }) {
  if (!version) return '설치될 버전을 정하지 못해 확인하지 못했습니다.'
  const result =
    status === 'affected'
      ? `취약점 ${countAdvisories(null, ids)}개`
      : status === 'unknown' ? '확인하지 못함' : '알려진 취약점 미발견'
  return `지금 설치하면 ${version} · ${result}`
}

// 한 패키지의 결과가 여럿이면(환경마다 버전이 다름) 가장 주의할 상태를 쓴다.
export function installedStatus(entries) {
  const found = entries.map((entry) => entry.security_status)
  return ['affected', 'unknown', 'no_known_vulnerabilities'].find((status) => found.includes(status))
}

// 화면에 보여줄 한 줄의 판정. 버전을 고정하지 않은 줄은 지금 설치되는 버전으로 확인한 결과를 쓴다.
export function itemStatus(item, unpinned = []) {
  const installed = unpinned.filter((entry) => entry.line_number === item.line_number)
  if (!installed.length) return item.security_status
  const status = installedStatus(installed)
  return status === 'no_known_vulnerabilities' ? 'unpinned' : status
}

// 패키지마다 한 번만 세기 위한 판정. 같은 패키지를 여러 줄에 적었으면 가장 주의할 것 하나를 쓴다.
export function packageStatuses({ items, unpinned }) {
  const order = ['affected', 'unknown', 'not_evaluated', 'unpinned', 'no_known_vulnerabilities']
  const found = new Map()
  for (const item of items) {
    const status = itemStatus(item, unpinned)
    const before = found.get(item.normalized_name)
    if (!before || order.indexOf(status) < order.indexOf(before)) found.set(item.normalized_name, status)
  }
  return [...found.values()]
}

export function unpinnedLines({ unpinned = [] }) {
  const byLine = {}
  for (const entry of unpinned) (byLine[entry.line_number] ||= []).push(entry)
  return Object.values(byLine)
}

// 파일에 없지만 같이 설치되는 패키지 중 취약점이 있는 것. 파일에도 적은 패키지는 패키지별 결과에서 센다.
export function transitiveAffected({ items, transitive = [] }) {
  const direct = new Set(items.map((item) => item.normalized_name))
  return transitive.filter((entry) => entry.security_status === 'affected' && !direct.has(entry.package))
}

export function transitiveSentence(run) {
  const found = transitiveAffected(run).map((entry) => ({ name: entry.package, groups: groupFindings(entry.findings) }))
  if (!found.length) return ''
  const total = found.reduce((sum, { groups }) => sum + groups.length, 0)
  const names = found.slice(0, 3).map(({ name }) => name).join(', ') + (found.length > 3 ? ' 등' : '')
  const unfixed = found.filter(({ groups }) => groups.some((group) => !group.fixedVersions.length))
  return [
    `파일에는 없지만 같이 설치되는 ${names}에 취약점 ${total}개가 있어요.`,
    unfixed.length ? `${unfixed.map(({ name }) => name).join(', ')}에는 아직 고친 버전이 없는 취약점이 있어요.` : '',
  ].filter(Boolean).join(' ')
}

// 같은 취약점의 GHSA·PYSEC 레코드를 하나로 묶고 심각한 순서로 정렬한다.
export function groupFindings(findings) {
  const groups = new Map()
  for (const finding of findings) {
    if (!groups.has(finding.group_id)) groups.set(finding.group_id, [])
    groups.get(finding.group_id).push(finding)
  }
  const severityRank = (value) => {
    const index = SEVERITY_ORDER.indexOf(value || '')
    return index < 0 ? SEVERITY_ORDER.length : index
  }
  return [...groups.entries()]
    .map(([id, records]) => ({
      id,
      records,
      affected: records.some((record) => record.judgement === 'affected'),
      severity: records.map((r) => r.severity).sort((a, b) => severityRank(a) - severityRank(b))[0] || '',
      summary: records.find((record) => record.summary)?.summary || '',
      cves: [...new Set(records.flatMap((r) => [r.osv_id, ...r.aliases]).filter((v) => v.startsWith('CVE-')))],
      fixedVersions: [...new Set(records.flatMap((record) => record.fixed_versions))],
    }))
    .sort((a, b) => severityRank(a.severity) - severityRank(b.severity) || a.id.localeCompare(b.id))
}

export function formatTime(value) {
  return value ? new Date(value).toLocaleString('ko-KR', { dateStyle: 'medium', timeStyle: 'short' }) : ''
}
