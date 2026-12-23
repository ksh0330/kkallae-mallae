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

// 현재 버전의 취약점 기록 수. 조회나 판정이 끝나지 않았으면 0건이라고 쓰지 않는다. 버전이 고정되지 않았으면 빈 문자열.
export function currentAdvisories(item) {
  if (!item?.pinned_version) return ''
  const count = item.findings.filter((finding) => finding.judgement === 'affected').length
  const incomplete =
    item.query_status !== 'success' || item.findings.some((finding) => finding.judgement === 'unknown')
  if (!incomplete) return `취약점 기록 ${count}건`
  return count ? `취약점 기록 ${count}건, 일부 미확인` : '미확인'
}

export function runErrorMessage(code) {
  return RUN_ERROR[code] || '파일을 분석하지 못했습니다.'
}

// 분석 요약을 화면에 보여줄 개수로 바꾼다. 버전을 고정하지 않은 줄은 not_evaluated에도 들어 있어 확인을 마친 만큼 뺀다.
// summary.unpinned가 없는 응답이면 나눌 수 없으므로 미확인과 버전 미고정을 함께 적는다.
export function countSummary({ affected, unknown, not_evaluated: skipped, no_known_vulnerabilities: clear, unpinned }) {
  const checked = unpinned ? unpinned.affected + unpinned.no_known_vulnerabilities : 0
  return {
    affected: affected + (unpinned?.affected ?? 0),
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
  const { affected, unconfirmed, checked, label } = countSummary(summary)
  if (affected) return { text: `취약점 발견 ${affected}개`, tone: 'block' }
  if (status === 'completed') return SECURITY_STATUS.no_known_vulnerabilities
  if (unconfirmed) return { text: `${label} ${unconfirmed}개`, tone: 'unknown' }
  return checked ? { text: `버전 미고정 ${checked}개`, tone: 'review' } : RUN_STATUS.partial
}

// 분석 한 번의 결과를 짧은 문구 목록으로 줄인다. 하나도 확인하지 못했으면 '취약점 발견 0개'라고 쓰지 않는다.
export function runSummary({ status, error_code: errorCode, summary }) {
  if (status === 'failed') return [runErrorMessage(errorCode)]
  const { affected, unconfirmed, unpinnedClear, label, mayHideAffected } = countSummary(summary)
  if (unconfirmed && unconfirmed === summary.items) return [`모두 ${label} ${unconfirmed}개`]
  return [
    ...(affected || !mayHideAffected ? [`취약점 발견 ${affected}개`] : []),
    ...(unconfirmed ? [`${label} ${unconfirmed}개`] : []),
    ...(unpinnedClear ? [`버전 미고정 중 미발견 ${unpinnedClear}개`] : []),
  ]
}

// 한 가지 안을 적용한 조합에 남는, 이 패키지의 취약점 기록 수
export const planAdvisories = (plan, name) =>
  plan.remaining
    .filter((entry) => entry.package === name && entry.judgement === 'affected')
    .reduce((total, entry) => total + entry.evidence_ids.length, 0)

export const COMPARISON_KINDS = [
  { key: 'new', text: '새로 생김', tone: 'block', hint: '이전 분석에는 없던 취약점입니다.' },
  { key: 'resolved', text: '해결됨', tone: 'pass', hint: '이전 분석에는 있었고 이번에는 없는 취약점입니다.' },
  { key: 'remaining', text: '그대로', tone: 'review', hint: '두 분석에 모두 있는 취약점입니다.' },
  { key: 'unconfirmed', text: '판단 못 함', tone: 'unknown', hint: '한쪽에서 확인하지 못해 해결됐는지 알 수 없습니다.' },
]

export function versionChange({ previous_version: before, version: after, removed }) {
  if (removed) return `${before || '버전 미정'} → 파일에서 뺌`
  if (!before || before === after) return after
  return `${before} → ${after || '버전 미정'}`
}

// 버전을 고정하지 않은 줄을 지금 설치되는 버전으로 확인한 결과(run.unpinned)를 한 줄로 줄인다.
export function installedCheck({ version, security_status: status, evidence_ids: ids }) {
  if (!version) return '설치될 버전을 정하지 못해 확인하지 못했습니다.'
  const result =
    status === 'affected'
      ? `취약점 기록 ${ids.length}건`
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

export function unpinnedLines({ unpinned = [] }) {
  const byLine = {}
  for (const entry of unpinned) (byLine[entry.line_number] ||= []).push(entry)
  return Object.values(byLine)
}

function installedHeadline(lines) {
  if (!lines.length) return ''
  const count = (status) => lines.filter((entries) => installedStatus(entries) === status).length
  const parts = [
    [count('affected'), '개에 알려진 취약점이 있고'],
    [count('no_known_vulnerabilities'), '개에서는 알려진 취약점을 찾지 못했고'],
    [count('unknown'), '개는 확인하지 못했고'],
  ].filter(([number]) => number).map(([number, text]) => `${number}${text}`)
  const sentence = parts.join(', ').replace(/있고$/, '있습니다').replace(/했고$/, '했습니다')
  return `버전을 정하지 않은 패키지 ${lines.length}개는 지금 설치되는 버전으로 살펴봤습니다. 그중 ${sentence}.`
}

// 패키지별 결과에는 없고 버전 조합을 계산해서 찾은 취약점. 버전을 정하지 않은 패키지와 간접 의존성이 여기에 나온다.
function advisoriesInPlans({ items, plans, unpinned = [] }) {
  const reported = new Set([
    ...items.filter((item) => item.security_status === 'affected').map((item) => item.normalized_name),
    ...unpinned.map((entry) => entry.package),
  ])
  const names = [...new Set(plans.flatMap((plan) => plan.remaining.map((entry) => entry.package)))]
  const found = names
    .filter((name) => !reported.has(name))
    .map((name) => ({ name, count: Math.max(...plans.map((plan) => planAdvisories(plan, name))) }))
    .filter(({ count }) => count)
  if (!found.length) return ''
  const total = found.reduce((sum, { count }) => sum + count, 0)
  const shown = found.slice(0, 3).map(({ name }) => name).join(', ')
  return `같이 설치될 버전까지 계산하면 패키지 ${found.length}개(${shown}${found.length > 3 ? ' 등' : ''})에 알려진 취약점 기록 ${total}건이 있습니다.`
}

// 분석 결과 화면의 요약. 확인하지 못한 패키지를 '취약점 없음'으로 읽히게 쓰지 않는다.
// 버전을 정하지 않은 줄은 지금 설치되는 버전으로 본 결과를 따로 한 문장으로 쓴다.
export function runHeadline(run) {
  const installed = unpinnedLines(run)
  const items = run.summary.items - installed.length
  const { affected, unknown } = run.summary
  const unconfirmed = unknown + run.summary.not_evaluated - installed.length
  const confirmed = items - unconfirmed
  const label = installed.length ? '버전을 정한 패키지' : '패키지'
  const every = `${label} ${items}개${items > 1 ? ' 모두' : '는'}`
  const lineNumbers = new Set(installed.map((entries) => entries[0].line_number))
  let first = ''
  if (!items) {
    first = ''
  } else if (affected) {
    first = `${label} ${items}개 중 ${affected}개에서 알려진 취약점을 찾았습니다.`
    if (unconfirmed) first += ` ${unconfirmed}개는 확인하지 못했습니다.`
  } else if (!unconfirmed) {
    first = `${label} ${items}개에서 알려진 취약점을 찾지 못했습니다.`
  } else if (confirmed) {
    first = `확인한 ${confirmed}개에서는 알려진 취약점을 찾지 못했습니다. ${unconfirmed}개는 확인하지 못했습니다.`
  } else if (
    run.items
      .filter((item) => !lineNumbers.has(item.line_number))
      .every((item) => item.input_status === 'version_not_pinned')
  ) {
    first = `${every} 버전이 하나로 정해지지 않아 취약점이 있는지 확인하지 못했습니다.`
  } else {
    first = `${every} 취약점이 있는지 확인하지 못했습니다.`
  }
  return [first, installedHeadline(installed), advisoriesInPlans(run)].filter(Boolean).join('\n')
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
