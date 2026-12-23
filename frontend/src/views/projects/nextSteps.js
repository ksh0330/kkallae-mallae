import { countSummary, groupFindings, itemStatus, runErrorMessage, transitiveAffected } from '@/views/analysis/labels'
import { unreadPackages, unreadSegment } from './dependencyFile'
import { packageKey } from './pickedPackages'
import { findVerdict } from './requests/verdicts'

// 펼쳐 보여 주는 할 일 수. 나머지는 접는다.
export const MAX_STEPS = 4
// 급한 순서. 여러 프로젝트의 할 일을 모을 때도 이 순서로 고른다.
const ORDER = ['conflict', 'vulnerable', 'upload', 'analyse', 'failed', 'review', 'decide', 'unconfirmed', 'unpinned']
const VISIBLE_PACKAGES = 2

export const sortSteps = (steps) => [...steps].sort((a, b) => ORDER.indexOf(a.kind) - ORDER.indexOf(b.kind))

// 분석 결과를 막대그래프 항목으로 바꾼다. file은 분석한 의존성 파일. 분석 결과 화면과 같은 말과 색을 쓴다.
export function runSegments(summary, file) {
  const { affected, transitive, unconfirmed, unpinnedClear, clear, label } = countSummary(summary)
  return [
    { tone: 'block', label: '취약한 패키지', count: affected - transitive },
    { tone: 'block', label: '함께 설치되는 취약 패키지', count: transitive },
    { tone: 'unknown', label, count: unconfirmed },
    { tone: 'review', label: '버전 미지정, 취약점 없음', count: unpinnedClear },
    { tone: 'pass', label: '알려진 취약점 없음', count: clear },
    unreadSegment(file),
  ]
}

// 승인을 기다리는 요청. 차단된 요청은 승인할 수 없으므로 어느 화면에서도 세지 않는다.
export const waitingRequests = (requests) =>
  (requests ?? []).filter(({ status, verdict }) => status === 'pending' && verdict !== 'block')

// 분석한 뒤에 팀의 Python 버전이나 운영체제가 바뀌지 않았는지. 분석에 환경 기록이 없으면 같다고 본다.
export function isSameEnvironment({ python_version: python, platforms }, run) {
  const used = run.environment
  if (!used?.python_version) return true
  return used.python_version === python && [...used.platforms].sort().join() === [...platforms].sort().join()
}

// 최신 의존성 파일을 지금 환경으로 분석한 가장 최근 결과. 그 전의 결과로는 할 일을 정하지 않는다.
export const findCurrentRun = (project, runs) => {
  const run = runs?.find((item) => item.dependency_file === project.latest_dependency_file?.id)
  return run && isSameEnvironment(project, run) ? run : undefined
}

// 예: urllib3 2.5.0 → 2.8.0 후보. 함께 설치되는 조합을 찾은 안에 있는 버전만 후보로 적는다.
export function describePackages({ items, plans, unpinned, recommendation }) {
  const severity = ['CRITICAL', 'HIGH', 'MODERATE', 'LOW']
  const rank = (item) => {
    const index = severity.indexOf(groupFindings(item.findings)[0]?.severity)
    return index < 0 ? severity.length : index
  }
  const resolved = plans.filter(({ status }) => status === 'resolved')
  const picked = resolved.find(({ strategy }) => strategy === recommendation?.strategy)
  const changes = (picked ? [picked] : resolved).flatMap((plan) => plan.changes)
  const worst = items
    .filter((item) => itemStatus(item, unpinned) === 'affected')
    .sort((a, b) => rank(a) - rank(b))
  // 같은 패키지를 두 파일에 적었어도 한 번만 말한다.
  const affected = worst.filter((item, index) => worst.findIndex((other) => other.normalized_name === item.normalized_name) === index)
  if (picked?.changes.length) {
    const changed = [...new Map(picked.changes.map((change) => [change.package, change])).values()]
    const shown = changed.slice(0, VISIBLE_PACKAGES).map((change) => `${change.package} ${change.from} → ${change.to} 후보`)
    return shown.join(', ') + (changed.length > shown.length ? ` 외 ${changed.length - shown.length}개` : '')
  }
  const names = affected.slice(0, VISIBLE_PACKAGES).map((item) => {
    const change = changes.find(({ package: name }) => name === item.normalized_name)
    return [item.package_name, item.pinned_version || '버전 미지정', change && `→ ${change.to} 후보`].filter(Boolean).join(' ')
  })
  const rest = affected.length - names.length
  return names.join(', ') + (rest > 0 ? ` 외 ${rest}개` : '')
}

// 취약점이 있는 패키지의 버전을 바꾸자는 요청이 모두 올라가 있으면 남은 일은 팀의 결정이다.
// 취약한 패키지의 기록에 고친 버전이 하나도 등록되지 않았으면 바꿀 버전이 없다.
export function isUnfixable({ items, unpinned }) {
  const affected = items.filter((item) => itemStatus(item, unpinned) === 'affected')
  return affected.length > 0 && affected.every((item) => {
    const groups = groupFindings(item.findings)
    return groups.length > 0 && groups.every((group) => !group.fixedVersions.length)
  })
}

// 함께 설치되는 패키지의 취약점은 요청으로 처리할 수 없으므로, 그것이 있으면 처리한 것으로 보지 않는다.
function isHandled(detail, requests) {
  const { items, unpinned } = detail
  const affectedItems = items.filter((item) => itemStatus(item, unpinned) === 'affected')
  if (!affectedItems.length || transitiveAffected(detail).length) return false
  const proposed = new Map(
    waitingRequests(requests)
      .filter(({ requirement }) => /[<>=~]/.test(requirement))
      .map(({ requirement }) => [packageKey(requirement), requirement]),
  )
  return affectedItems
    .every((item) => {
      const requirement = proposed.get(item.normalized_name)
      return requirement && !(item.pinned_version && requirement.includes(`==${item.pinned_version}`))
    })
}

// 저장된 데이터에서 근거를 찾은 할 일만 돌려준다. requests와 runs는 불러오지 못했으면 null이고, 그때는 추측하지 않는다.
// analysis는 최신 분석의 상세 결과. 없으면 패키지 이름 대신 개수를 적는다.
export function findNextSteps({ project, requests, runs, analysis = null }) {
  const page = (hash) => ({ name: 'project-detail', params: { projectId: project.id }, hash })
  const steps = []
  const add = (kind, icon, title, text, button, to) =>
    steps.push({ key: `${project.id}-${kind}`, kind, icon, title, text, button, to, projectName: project.name })
  // 바꿀 버전이 없는 대응. 단계는 끝난 것으로 보되 남은 취약점 수를 적어 둔다.
  const block = (findings) => Object.assign(steps.at(-1), { isBlocked: true, unfixed: groupFindings(findings).length })

  const file = project.latest_dependency_file
  const run = findCurrentRun(project, runs)

  if (!file) {
    add('upload', 'upload', '의존성 파일 준비하기', '패키지를 골라 새로 만들거나 쓰던 파일을 올립니다.', '파일 준비', page('#files'))
  } else if (runs && !run) {
    if (runs.some((item) => item.dependency_file === file.id)) {
      add('analyse', 'search', '바뀐 팀 환경으로 다시 분석하기', 'Python 버전이나 운영체제가 변경되었습니다.', '분석 시작', page('#analysis'))
    } else {
      add('analyse', 'search', '최신 의존성 파일 분석하기', '아직 분석하지 않은 파일입니다.', '분석 시작', page('#analysis'))
    }
  }

  if (run) {
    const result = { name: 'analysis-detail', params: { analysisId: run.id } }
    const { affected, unconfirmed, unpinnedClear, label } = countSummary(run.summary)
    const detail = analysis?.id === run.id ? analysis : null
    if (run.status === 'failed') {
      add('failed', 'info', '분석하지 못한 이유 보기', runErrorMessage(run.error_code), '이유 보기', result)
    } else {
      const conflicts = detail?.conflicts ?? []
      if (conflicts.length) {
        add('conflict', 'alert', `버전 충돌 ${conflicts.length}건 풀기`, conflicts[0].message, '충돌 보기', result)
      }
      // 개수는 분석 결과의 막대에서 보여주므로 여기에는 무엇을 왜 할지만 적는다.
      // 버전을 지정하지 않은 줄에서만 나왔으면 버전을 정하는 것이 대응이다.
      let isOpenOnly = false
      if (affected && !(detail && isHandled(detail, requests))) {
        const { transitive } = countSummary(run.summary)
        const found = detail && affected === transitive ? transitiveAffected(detail) : []
        if (found.length) {
          // 파일에 적은 패키지는 문제가 없고 함께 설치되는 패키지에만 있다.
          const names = found.slice(0, VISIBLE_PACKAGES).map((entry) => entry.package).join(', ')
          const isUnfixed = found.every((entry) => entry.findings.every((finding) => !finding.fixed_versions.length))
          add(
            'vulnerable', 'alert', isUnfixed ? '수정된 버전이 아직 없습니다' : '함께 설치되는 패키지의 취약점 확인하기',
            `함께 설치되는 ${names}에서 취약점이 발견되었습니다.`, '취약점 보기', { ...result, hash: '#items' },
          )
          // 바꿀 버전이 없으므로 알리기만 하고 단계는 끝난 것으로 본다.
          if (isUnfixed) block(found.flatMap((entry) => entry.findings))
        } else if (detail && isUnfixable(detail)) {
          add('vulnerable', 'alert', '수정된 버전이 아직 없습니다', describePackages(detail), '취약점 보기', { ...result, hash: '#items' })
          block(detail.items.filter((item) => itemStatus(item, detail.unpinned) === 'affected').flatMap((item) => item.findings))
        } else {
          isOpenOnly = !run.summary.affected && !transitive
          add(
            'vulnerable', 'alert', '취약한 패키지의 버전 변경',
            detail ? describePackages(detail) : '분석에서 알려진 취약점을 찾았습니다. 변경할 버전을 확인하세요.', '대응 방법 보기',
            isOpenOnly ? { ...result, hash: '#pins' } : result,
          )
        }
      }
      // 버전 지정은 권장 사항이라 단계 완료를 막지 않는다.
      if (unpinnedClear && !isOpenOnly) {
        add('unpinned', 'spark', 'AI로 버전 정하기', '버전을 지정하지 않으면 설치 시점에 따라 달라질 수 있습니다.', '추천받기', { ...result, hash: '#pins' })
        steps.at(-1).isOptional = true
      }
      if (unconfirmed) {
        add('unconfirmed', 'info', `${label} 항목 살펴보기`, '취약점이 있는지 확인하지 못한 항목이 있습니다.', '이유 보기', { ...result, hash: '#items' })
      } else if (unreadPackages(file).length) {
        add('unconfirmed', 'info', '파일에서 읽지 못한 패키지 살펴보기', '분석에 들어가지 않아 취약점이 있는지 알 수 없습니다.', '이유 보기', { ...result, hash: '#unread' })
      }
    }
  }

  // 지금 승인할 수 있는 요청만. 판정이 통과가 아닌 것은 먼저 따로 알린다.
  const waiting = waitingRequests(requests).filter((request) => request.can_approve)
  const ask = (kind, icon, title, list) => {
    // 목록은 새 것부터이므로 마지막이 가장 오래된 요청이다.
    const oldest = list.at(-1)
    if (!oldest) return
    const rest = list.length > 1 ? ` 외 ${list.length - 1}개` : ''
    add(kind, icon, title, `${oldest.requirement} (${findVerdict(oldest.verdict).label})${rest}`, '요청 보기', page(`#request-${oldest.id}`))
  }
  ask('review', 'alert', '확인이 필요한 요청 검토하기', waiting.filter(({ verdict }) => verdict !== 'pass'))
  ask('decide', 'check', '요청 승인하기', waiting.filter(({ verdict }) => verdict === 'pass'))
  return sortSteps(steps)
}

// 프로젝트의 진행 단계. 파일과 분석 상태, 남은 대응으로 정한다. 추가 요청의 승인은 단계에 넣지 않고 할 일로만 알린다.
export function findStages({ project, runs, steps }) {
  const run = findCurrentRun(project, runs)
  const hasFile = Boolean(project.latest_dependency_file)
  const isAnalysed = Boolean(run) && run.status !== 'failed'
  const isLeft = steps.some(({ kind, isBlocked }) =>
    !isBlocked && ['conflict', 'vulnerable', 'unconfirmed'].includes(kind))
  const current = !hasFile ? 0 : !isAnalysed ? 1 : isLeft ? 2 : -1
  const unfixed = steps.find(({ isBlocked }) => isBlocked)?.unfixed
  const page = (hash) => ({ hash })
  return [
    { icon: 'upload', title: '의존성 파일', done: hasFile, to: page('#files') },
    { icon: 'search', title: '분석', done: isAnalysed, to: page('#analysis') },
    {
      icon: 'alert', title: '취약점 대응',
      done: isAnalysed && !isLeft,
      text: steps.some(({ isBlocked }) => isBlocked) ? '수정된 버전 없음'
        : countSummary(run?.summary ?? {}).affected ? '요청을 올림' : '알려진 취약점 없음',
      to: isAnalysed ? { name: 'analysis-detail', params: { analysisId: run.id } } : null,
      remaining: unfixed ? `수정된 버전을 기다리는 취약점 ${unfixed}개` : '',
    },
  ].map((stage, index) => {
    const isCurrent = index === current
    const isDone = stage.done && !isCurrent
    return { ...stage, isCurrent, isDone, text: isCurrent ? '지금 할 차례' : isDone ? (stage.text ?? '완료') : '아직' }
  })
}
