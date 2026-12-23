export const PLATFORMS = [
  { value: 'windows', label: 'Windows' },
  { value: 'macos', label: 'macOS' },
  { value: 'linux', label: 'Linux' },
]

export function platformLabels(values) {
  return PLATFORMS.filter(({ value }) => values.includes(value)).map(({ label }) => label).join(', ')
}

// 지금 쓰는 컴퓨터의 운영체제. 휴대전화처럼 알 수 없으면 Windows로 둔다.
export function currentPlatform() {
  if (/Android/.test(navigator.userAgent)) return 'windows'
  if (/Mac OS X|Macintosh/.test(navigator.userAgent)) return 'macos'
  return /Linux/.test(navigator.userAgent) ? 'linux' : 'windows'
}
