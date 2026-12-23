// 분석 API의 상태 값을 화면 문구로 바꾼다. 조회 실패와 '취약점 없음'을 같은 문구로 쓰지 않는다.
export const RUN_STATUS = {
  completed: { text: '분석 완료', tone: 'pass' },
  partial: { text: '미확인 있음', tone: 'unknown' },
  failed: { text: '분석 실패', tone: 'block' },
  pending: { text: '대기 중', tone: 'unknown' },
}

export const SECURITY_STATUS = {
  affected: { text: '취약점 발견', tone: 'block' },
  unknown: { text: '미확인', tone: 'unknown' },
  not_evaluated: { text: '조회하지 않음', tone: 'unknown' },
  no_known_vulnerabilities: { text: '알려진 취약점 미발견', tone: 'pass' },
}

export const PLAN_STATUS = {
  resolved: { text: '같이 설치 가능', tone: 'pass' },
  conflict: { text: '맞는 조합 없음', tone: 'block' },
  unknown: { text: '확인하지 못함', tone: 'unknown' },
}

export const STRATEGY = {
  keep_major: { title: '주 버전 유지', hint: '파일에 적은 패키지는 버전 맨 앞 숫자를 그대로 둡니다. 코드 수정 부담을 줄이고 싶을 때' },
  resolve_all: { title: '취약점 최소화', hint: '버전 맨 앞 숫자가 바뀌는 것도 허용합니다. 사용법이 달라질 수 있습니다' },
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
  osv_timeout: '취약점 조회 시간이 초과되었습니다. 잠시 후 다시 분석하세요.',
  osv_failed: '취약점 조회에 실패했습니다. 잠시 후 다시 분석하세요.',
}

const RUN_ERROR = {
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

// 분석 한 번의 결과를 한 줄로 줄인다. 하나도 확인하지 못했으면 '취약점 발견 0개'라고 쓰지 않는다.
export function runSummary({ status, error_code: errorCode, summary }) {
  if (status === 'failed') return runErrorMessage(errorCode)
  const unconfirmed = summary.unknown + summary.not_evaluated
  if (unconfirmed && unconfirmed === summary.items) return `패키지 ${summary.items}개 · 모두 미확인`
  return [
    `패키지 ${summary.items}개`,
    `취약점 발견 ${summary.affected}개`,
    ...(unconfirmed ? [`미확인 ${unconfirmed}개`] : []),
  ].join(' · ')
}

// 한 가지 안을 적용한 조합에 남는, 이 패키지의 취약점 기록 수
export const planAdvisories = (plan, name) =>
  plan.remaining
    .filter((entry) => entry.package === name && entry.judgement === 'affected')
    .reduce((total, entry) => total + entry.evidence_ids.length, 0)

// 패키지별 결과에는 없고 버전 조합을 계산해서 찾은 취약점. 버전을 정하지 않은 패키지와 간접 의존성이 여기에 나온다.
function advisoriesInPlans({ items, plans }) {
  const reported = new Set(
    items.filter((item) => item.security_status === 'affected').map((item) => item.normalized_name),
  )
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
export function runHeadline(run) {
  const { items, affected, unknown, not_evaluated: skipped } = run.summary
  const unconfirmed = unknown + skipped
  const confirmed = items - unconfirmed
  const every = `패키지 ${items}개${items > 1 ? ' 모두' : '는'}`
  let first
  if (affected) {
    first = `패키지 ${items}개 중 ${affected}개에서 알려진 취약점을 찾았습니다.`
    if (unconfirmed) first += ` ${unconfirmed}개는 확인하지 못했습니다.`
  } else if (!unconfirmed) {
    first = `패키지 ${items}개에서 알려진 취약점을 찾지 못했습니다.`
  } else if (confirmed) {
    first = `확인한 ${confirmed}개에서는 알려진 취약점을 찾지 못했고, ${unconfirmed}개는 확인하지 못했습니다.`
  } else if (run.items.every((item) => item.input_status === 'version_not_pinned')) {
    first = `${every} 버전이 하나로 정해지지 않아 취약점이 있는지 확인하지 못했습니다.`
  } else {
    first = `${every} 취약점이 있는지 확인하지 못했습니다.`
  }
  return [first, advisoriesInPlans(run)].filter(Boolean).join(' ')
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
