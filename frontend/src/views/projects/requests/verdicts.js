// 엄격한 순서. 색만으로 구분하지 않도록 모양과 글자를 함께 쓴다.
export const VERDICTS = [
  {
    value: 'block',
    label: '차단',
    icon: 'M5 1h6l4 4v6l-4 4H5l-4-4V5zM5 7v2h6V7z',
    summary: '승인할 수 없습니다. 이유를 확인하고 다른 패키지를 찾아보세요.',
  },
  {
    value: 'review',
    label: '확인 필요',
    icon: 'M8 1l7.5 14H.5zM7 6v4h2V6zM7 11.5v2h2v-2z',
    summary: '아래 이유를 확인하고 결정하세요.',
  },
  {
    value: 'unknown',
    label: '미확인',
    icon: 'M1 1h14v14H1zM3 3v10h10V3zM5 7v2h6V7z',
    summary: '확인하지 못한 항목이 있습니다. 문제가 없다는 뜻이 아닙니다.',
  },
  {
    value: 'pass',
    label: '통과',
    icon: 'M8 1a7 7 0 100 14A7 7 0 008 1zM7 11.4L3.8 8.2l1.4-1.4L7 8.6l3.8-3.8 1.4 1.4z',
    summary: '이 요청으로 새로 생기는 알려진 문제를 찾지 못했습니다. 안전이나 호환성을 보장하지 않습니다.',
  },
]

export const findVerdict = (value) =>
  VERDICTS.find((verdict) => verdict.value === value) ?? VERDICTS.find(({ value: v }) => v === 'unknown')

export const STATUS_ICONS = { pending: 'clock', approved: 'check', rejected: 'close', cancelled: 'close' }
export const STATUS_LABELS = { pending: '대기', approved: '승인', rejected: '거절', cancelled: '취소' }
export const ENVIRONMENT_TONES = { resolved: 'pass', conflict: 'block', unknown: 'unknown' }
export const ENVIRONMENT_LABELS = { resolved: '같이 설치 가능', conflict: '같이 설치 불가', unknown: '미확인' }
