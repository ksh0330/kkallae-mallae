import { unreadPackages, unreadSegment } from '@/views/projects/dependencyFile'
import { describePackages, isUnfixable } from '@/views/projects/nextSteps'
import { RUN_ERROR, RUN_STATUS, STRATEGY, installedStatus, packageStatuses, transitiveAffected, unpinnedLines } from './labels'

const VISIBLE_PACKAGES = 2

// 막대그래프 항목. 아래 패키지별 결과에 붙은 판정과 같은 기준으로 센다.
export function resultSegments({ items, unpinned, transitive, source_file: file }) {
  const packages = packageStatuses({ items, unpinned })
  const count = (...statuses) => packages.filter((status) => statuses.includes(status)).length
  return [
    { tone: 'block', label: '취약한 패키지', count: count('affected') },
    { tone: 'block', label: '함께 설치되는 취약 패키지', count: transitiveAffected({ items, transitive }).length },
    { tone: 'unknown', label: '미확인', count: count('unknown', 'not_evaluated') },
    { tone: 'review', label: '버전 미지정, 취약점 없음', count: count('unpinned') },
    { tone: 'pass', label: '알려진 취약점 없음', count: count('no_known_vulnerabilities') },
    unreadSegment(file),
  ]
}

// 버전을 고정하지 않았지만 지금 설치되는 버전으로 확인을 마친 줄
const checkedLines = (run) => unpinnedLines(run).filter((entries) => installedStatus(entries) !== 'unknown')

// 바꿀 버전을 찾은 안이 있는지. 있으면 취약점을 먼저 해결하고, 고정할 버전 추천은 그다음에 보여준다.
export const planChanges = (run) => {
  const changed = run.plans.filter((plan) => plan.changes.length)
  return (changed.find(({ strategy }) => strategy === run.recommendation?.strategy) ?? changed[0])?.changes ?? null
}

// 패키지끼리 버전 충돌 없이 설치되는지. 서버가 계산한 두 방법의 결과로만 말하고, 계산이 없으면 null.
export function installStatus({ plans = [], source_file: file, conflicts = [] }) {
  if (conflicts.length) return { text: `충돌 ${conflicts.length}건`, tone: 'block' }
  if (!plans.length) return null
  const solved = plans.filter((plan) => plan.status === 'resolved')
  if (!solved.length) {
    return plans.every((plan) => plan.status === 'conflict')
      ? { text: '맞는 조합 없음', tone: 'block' }
      : { text: '확인하지 못함', tone: 'unknown' }
  }
  const scope = unreadPackages(file).length ? ' (읽은 패키지 기준)' : ''
  const changed = solved.every((plan) => plan.changes.length)
  return { text: `${changed ? '변경하면 충돌 없음' : '충돌 없음'}${scope}`, tone: 'pass' }
}

// 결과 화면에서 가장 크게 보여줄 말. 분석이 끝났다는 상태가 아니라 무엇을 찾았는지 쓴다. 개수는 아래 막대에서 보여준다.
// 찾지 못했을 때는 tone을 비워 안전하다는 뜻의 초록색으로 보이지 않게 한다.
// 서버는 버전을 고정하지 않은 줄이 있으면 partial로 준다. 정말 확인하지 못한 것이 있을 때만 미확인이라고 쓴다.
export function resultStatus(run) {
  if (run.status !== 'partial' && run.status !== 'completed') return RUN_STATUS[run.status]
  const [affected, installedOnly, unconfirmed] = resultSegments(run).map(({ count }) => count)
  if (affected || installedOnly) return { text: '취약점 발견', tone: 'block' }
  if (run.status === 'completed') return { text: '알려진 취약점 없음', tone: '' }
  if (unconfirmed || unreadPackages(run.source_file).length) return { text: '확인하지 못한 항목 있음', tone: 'unknown' }
  return checkedLines(run).length ? { text: '알려진 취약점 없음', tone: '' } : RUN_STATUS.partial
}

// 버전을 고정하지 않았다는 것은 결과와 따로 알린다.
export function unpinnedNote(run) {
  const count = run.status === 'failed' ? 0 : checkedLines(run).length
  return count ? `버전을 지정하지 않은 ${count}개는 현재 설치되는 버전으로 확인했습니다.` : ''
}

// 분석 결과에서 이어서 할 일. 저장된 결과에 근거가 있을 때만 돌려준다.
export function resultSteps(run) {
  const steps = []
  const add = (kind, icon, title, text, button, to) => steps.push({ key: kind, kind, icon, title, text, button, to })

  if (run.status === 'failed') {
    // 파일 때문에 실패했을 때만 파일을 고치라고 한다. 다른 이유면 위의 다시 분석 버튼을 쓴다.
    if (RUN_ERROR[run.error_code]) {
      add('failed', 'upload', '의존성 파일을 고쳐서 다시 올리기', '새 파일을 올린 뒤 다시 분석하세요.', '파일 올리기', {
        name: 'project-detail', params: { projectId: run.project.id }, hash: '#files',
      })
    }
    return steps
  }

  const [affected, installedOnly, unconfirmed] = resultSegments(run).map(({ count }) => count)
  const changes = planChanges(run)
  const checked = checkedLines(run)
  // 충돌이 있으면 설치부터 안 되므로 먼저 알린다.
  if (run.conflicts?.length) {
    const fix = run.plans.find((plan) => plan.status === 'resolved' && plan.changes.length
      && plan.strategy === run.recommendation?.strategy)
      ?? run.plans.find((plan) => plan.status === 'resolved' && plan.changes.length)
    if (fix) {
      add('conflict', 'alert', `버전 충돌 ${run.conflicts.length}건 풀기`, `'${STRATEGY[fix.strategy].title}' 방법으로 변경하면 충돌이 해결됩니다.`,
        '변경 가능한 버전 보기', { hash: '#plans' })
    } else {
      add('conflict', 'alert', `버전 충돌 ${run.conflicts.length}건 풀기`, '함께 설치할 수 있는 조합이 없습니다. 충돌하는 패키지의 버전을 확인하세요.',
        '충돌 보기', { hash: '#conflicts' })
    }
  }
  if (changes) {
    add('vulnerable', 'refresh', '취약한 패키지의 버전 변경', describePackages(run), '두 가지 방법 비교하기', { hash: '#plans' })
  } else if (affected && isUnfixable(run)) {
    add('vulnerable', 'alert', '수정된 버전이 아직 없습니다', '현재 버전을 두고 새 버전을 기다리거나 대체 패키지를 검토하세요.', '취약점 보기', { hash: '#items' })
  } else if (affected && checked.length) {
    add('vulnerable', 'spark', 'AI로 버전 정하기', '두 가지 방법에서는 취약점을 줄일 버전을 찾지 못했습니다. 버전을 지정하지 않은 패키지부터 정해 보세요.', '정하러 가기', { hash: '#pins' })
  } else if (affected) {
    add('vulnerable', 'alert', '취약점이 발견된 패키지 확인하기', '취약점을 줄일 버전 조합을 찾지 못했습니다. 패키지별 취약점을 확인하세요.', '취약점 보기', { hash: '#items' })
  } else if (installedOnly) {
    const found = transitiveAffected(run)
    const names = found.slice(0, VISIBLE_PACKAGES).map((entry) => entry.package).join(', ')
    const unfixable = found.every((entry) => entry.findings.every((finding) => !finding.fixed_versions.length))
    add('vulnerable', 'alert', unfixable ? '수정된 버전이 아직 없습니다' : '함께 설치되는 패키지의 취약점 확인하기',
      unfixable
        ? `파일에 없지만 함께 설치되는 ${names}의 취약점입니다. 새 버전을 기다리거나 대체 패키지를 검토하세요.`
        : `파일에 없지만 함께 설치되는 ${names}에 취약점이 있습니다.`,
      '취약점 보기', { hash: '#items' })
  }
  if (unconfirmed) {
    add('unconfirmed', 'info', '확인하지 못한 항목 살펴보기', '이유와 해결 방법을 확인하세요.', '이유 보기', { hash: '#items' })
  } else if (unreadPackages(run.source_file).length) {
    add('unconfirmed', 'info', '파일에서 읽지 못한 패키지 살펴보기', '분석에 들어가지 않아 취약점이 있는지 알 수 없습니다.', '이유 보기', { hash: '#unread' })
  }
  if (checked.length && !(affected && !changes)) {
    const names = checked.slice(0, VISIBLE_PACKAGES).map((entries) =>
      `${entries[0].package} ${entries.map(({ version }) => version).join(' 또는 ')}`)
    const rest = checked.length - names.length
    const text = checked.length === 1
      ? `${checked[0][0].package}의 버전을 지정하지 않아 지금은 ${checked[0].map(({ version }) => version).join(' 또는 ')} 버전이 설치됩니다.`
      : `버전을 지정하지 않아 지금은 ${names.join(', ')}${rest ? ` 외 ${rest}개` : ''} 버전이 설치됩니다.`
    add('unpinned', 'spark', 'AI로 버전 정하기', text, '정하러 가기', { hash: '#pins' })
    steps.at(-1).isOptional = true
  }
  return steps
}
