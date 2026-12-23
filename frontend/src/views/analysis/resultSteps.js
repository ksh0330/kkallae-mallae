import { RUN_ERROR, itemStatus } from './labels'

const VISIBLE_CHANGES = 2

// 막대그래프 항목. 아래 패키지별 결과에 붙은 판정과 같은 기준으로 센다.
export function resultSegments({ items, unpinned }) {
  const count = (...statuses) => items.filter((item) => statuses.includes(itemStatus(item, unpinned))).length
  return [
    { tone: 'block', label: '취약점 발견', count: count('affected') },
    { tone: 'unknown', label: '미확인', count: count('unknown', 'not_evaluated') },
    { tone: 'pass', label: '알려진 취약점 미발견', count: count('no_known_vulnerabilities') },
  ]
}

// 분석 결과에서 이어서 할 일. 저장된 결과에 근거가 있을 때만 돌려준다.
export function resultSteps(run) {
  const steps = []
  const add = (kind, icon, title, text, to) => steps.push({ key: kind, kind, icon, title, text, to })

  if (run.status === 'failed') {
    // 파일 때문에 실패했을 때만 파일을 고치라고 한다. 다른 이유면 위의 다시 분석 버튼을 쓴다.
    if (RUN_ERROR[run.error_code]) {
      add('failed', 'upload', '의존성 파일을 고쳐서 다시 올리기', '새 파일을 올린 뒤 다시 분석하세요.', {
        name: 'project-detail', params: { projectId: run.project.id }, hash: '#files',
      })
    }
    return steps
  }

  const [affected, unconfirmed] = resultSegments(run).map(({ count }) => count)
  const changes = run.plans.find((plan) => plan.status === 'resolved' && plan.changes.length)?.changes
  if (changes) {
    const names = changes.slice(0, VISIBLE_CHANGES).map((change) => `${change.package} ${change.from} → ${change.to} 후보`)
    const rest = changes.length - names.length
    add('vulnerable', 'refresh', '바꿀 버전 후보 비교하기', names.join(', ') + (rest ? ` 외 ${rest}개` : ''), { hash: '#plans' })
  } else if (affected) {
    add('vulnerable', 'alert', `취약점이 있는 패키지 ${affected}개 확인하기`, '취약점 내용과 고친 버전을 확인하세요.', { hash: '#items' })
  }
  if (unconfirmed) {
    add('unconfirmed', 'info', `확인하지 못한 패키지 ${unconfirmed}개 보기`, '이유와 해결 방법을 확인하세요.', { hash: '#items' })
  }
  return steps
}
