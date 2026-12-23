import { platformLabels } from '@/views/projects/platforms'

export const OUTCOMES = [
  { value: 'question', label: '질문' },
  { value: 'info', label: '정보' },
  { value: 'conflict', label: '버전 충돌' },
  { value: 'security', label: '취약점' },
]

export const outcomeLabel = (value) => OUTCOMES.find((outcome) => outcome.value === value)?.label ?? ''

// 작성자가 적은 값만 꼬리표로 만든다. 예: 질문, PyYAML 6.0, Windows, Python 3.11.9
export function postTags(post) {
  return [
    { text: outcomeLabel(post.outcome) },
    { text: post.package && [post.package.name, post.package_version].filter(Boolean).join(' ') },
    { text: platformLabels(post.platforms ?? []) },
    { text: post.python_version && `Python ${post.python_version}` },
  ].filter(({ text }) => text)
}
