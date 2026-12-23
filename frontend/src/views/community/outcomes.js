import { platformLabels } from '@/views/projects/platforms'

export const OUTCOMES = [
  { value: 'installed', label: '설치 성공', icon: 'check' },
  { value: 'failed', label: '설치 실패', icon: 'close' },
  { value: 'workaround', label: '우회 방법', icon: 'refresh' },
  { value: 'conflict', label: '버전 충돌' },
  { value: 'security', label: '취약점' },
  { value: 'question', label: '질문' },
  { value: 'info', label: '정보' },
]

export const outcomeLabel = (value) => OUTCOMES.find((outcome) => outcome.value === value)?.label ?? ''

// 작성자가 적은 값만 꼬리표로 만든다. 예: 설치 실패, PyYAML 6.0, Windows, Python 3.11.9
export function postTags(post) {
  return [
    { text: outcomeLabel(post.outcome), icon: OUTCOMES.find(({ value }) => value === post.outcome)?.icon },
    { text: post.package && [post.package.name, post.package_version].filter(Boolean).join(' ') },
    { text: platformLabels(post.platforms ?? []) },
    { text: post.python_version && `Python ${post.python_version}` },
  ].filter(({ text }) => text)
}
