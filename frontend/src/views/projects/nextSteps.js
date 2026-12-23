import { countSummary, groupFindings, itemStatus, runErrorMessage } from '@/views/analysis/labels'
import { findVerdict } from './requests/verdicts'

export const MAX_STEPS = 3
// 급한 순서. 여러 프로젝트의 할 일을 모을 때도 이 순서로 고른다.
const ORDER = ['upload', 'vulnerable', 'decide', 'analyse', 'failed', 'unconfirmed', 'unpinned']
const VISIBLE_PACKAGES = 2

export const sortSteps = (steps) => [...steps].sort((a, b) => ORDER.indexOf(a.kind) - ORDER.indexOf(b.kind))

// 분석 결과를 막대그래프 항목으로 바꾼다. 분석 결과 화면과 같은 말과 색을 쓴다.
export function runSegments(summary) {
  const { affected, unconfirmed, unpinnedClear, clear, label } = countSummary(summary)
  return [
    { tone: 'block', label: '취약점 발견', count: affected },
    { tone: 'unknown', label, count: unconfirmed },
    { tone: 'review', label: '버전 미고정 중 미발견', count: unpinnedClear },
    { tone: 'pass', label: '알려진 취약점 미발견', count: clear },
  ]
}

// 승인을 기다리는 요청. 차단된 요청은 승인할 수 없으므로 어느 화면에서도 세지 않는다.
export const waitingRequests = (requests) =>
  (requests ?? []).filter(({ status, verdict }) => status === 'pending' && verdict !== 'block')

// 최신 의존성 파일을 분석한 가장 최근 결과. 파일이 바뀌기 전의 결과로는 할 일을 정하지 않는다.
export const findCurrentRun = (project, runs) =>
  runs?.find((run) => run.dependency_file === project.latest_dependency_file?.id)

// 예: urllib3 2.5.0 → 2.8.0 후보. 함께 설치되는 조합을 찾은 안에 있는 버전만 후보로 적는다.
function describePackages({ items, plans, unpinned }) {
  const severity = ['CRITICAL', 'HIGH', 'MODERATE', 'LOW']
  const rank = (item) => {
    const index = severity.indexOf(groupFindings(item.findings)[0]?.severity)
    return index < 0 ? severity.length : index
  }
  const changes = plans.filter(({ status }) => status === 'resolved').flatMap((plan) => plan.changes)
  const affected = items
    .filter((item) => itemStatus(item, unpinned) === 'affected')
    .sort((a, b) => rank(a) - rank(b))
  const names = affected.slice(0, VISIBLE_PACKAGES).map((item) => {
    const change = changes.find(({ package: name }) => name === item.normalized_name)
    return [item.package_name, item.pinned_version || '버전 미고정', change && `→ ${change.to} 후보`].filter(Boolean).join(' ')
  })
  const rest = affected.length - names.length
  return names.join(', ') + (rest > 0 ? ` 외 ${rest}개` : '')
}

// 저장된 데이터에서 근거를 찾은 할 일만 돌려준다. requests와 runs는 불러오지 못했으면 null이고, 그때는 추측하지 않는다.
// analysis는 최신 분석의 상세 결과. 없으면 패키지 이름 대신 개수를 적는다.
export function findNextSteps({ project, requests, runs, analysis = null }) {
  const page = (hash) => ({ name: 'project-detail', params: { projectId: project.id }, hash })
  const steps = []
  const add = (kind, icon, title, text, to) =>
    steps.push({ key: `${project.id}-${kind}`, kind, icon, title, text, to, projectName: project.name })

  const file = project.latest_dependency_file
  const run = findCurrentRun(project, runs)

  if (!file) {
    add('upload', 'upload', '의존성 파일 올리기', 'requirements.txt를 올리면 취약점을 찾을 수 있습니다.', page('#files'))
  } else if (runs && !run) {
    add('analyse', 'search', '최신 의존성 파일 분석하기', '아직 분석하지 않은 파일입니다.', page('#analysis'))
  }

  if (run) {
    const result = { name: 'analysis-detail', params: { analysisId: run.id } }
    const { affected, unconfirmed, unpinnedClear, label } = countSummary(run.summary)
    // 버전 미고정은 줄 단위로 세므로 패키지 개수라고 쓰지 않는다.
    const unit = run.summary.unpinned?.affected ? '항목' : '패키지'
    if (run.status === 'failed') {
      add('failed', 'info', '분석하지 못한 이유 보기', runErrorMessage(run.error_code), result)
    } else if (affected) {
      const text = analysis?.id === run.id ? describePackages(analysis) : `${unit} ${run.summary.items}개 중 ${affected}개에서 찾았습니다.`
      add('vulnerable', 'alert', `취약점이 있는 ${unit} ${affected}개 확인하기`, text, result)
    } else if (unconfirmed) {
      add('unconfirmed', 'info', `${label} ${unconfirmed}개 보기`, '이유와 해결 방법을 확인하세요.', result)
    } else if (unpinnedClear) {
      add('unpinned', 'info', `버전 미고정 ${unpinnedClear}개 보기`, '지금 설치되는 버전에서는 알려진 취약점을 찾지 못했습니다.', result)
    }
  }

  // 내가 지금 승인할 수 있는 요청만
  const waiting = waitingRequests(requests).filter((request) => request.can_approve)
  const oldest = waiting.at(-1)
  if (oldest) {
    add(
      'decide', 'check', `추가 요청 ${waiting.length}개 결정하기`,
      `${waiting.length > 1 ? '가장 오래된 요청: ' : ''}${oldest.requirement} · ${findVerdict(oldest.verdict).label}`,
      page(`#request-${oldest.id}`),
    )
  }
  return sortSteps(steps)
}
