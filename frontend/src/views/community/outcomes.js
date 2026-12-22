import { platformLabels } from '@/views/projects/platforms'

export const OUTCOMES = [
  { value: 'installed', label: '설치 성공' },
  { value: 'failed', label: '설치 실패' },
  { value: 'workaround', label: '우회 방법' },
]

export const outcomeLabel = (value) => OUTCOMES.find((outcome) => outcome.value === value)?.label ?? ''

// 작성자가 적은 값만 이어 붙인다. 예: 설치 실패 · PyYAML 6.0 · Windows · Python 3.11.9
export function describePost(post) {
  return [
    outcomeLabel(post.outcome),
    post.package && [post.package.name, post.package_version].filter(Boolean).join(' '),
    platformLabels([post.platform]),
    post.python_version && `Python ${post.python_version}`,
  ]
    .filter(Boolean)
    .join(' · ')
}
