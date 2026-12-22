// 카탈로그 상태를 화면 문구로 바꾼다. 조회 실패를 '취약점 없음'으로 보이지 않게 한다.
export const SECURITY = {
  affected: { text: '취약점 있음', tone: 'block' },
  unknown: { text: '미확인', tone: 'unknown' },
  no_known_vulnerabilities: { text: '알려진 취약점 미발견', tone: 'pass' },
}

export const INSTALL = {
  resolved: { text: '함께 설치 가능', tone: 'pass' },
  conflict: { text: '함께 설치 불가', tone: 'block' },
  unknown: { text: '계산하지 못함', tone: 'unknown' },
}

export const DEPENDENCY_NOTE = {
  collected: '최신 버전이 선언한 필수 의존성이 없습니다.',
  not_provided: 'PyPI가 의존성 정보를 제공하지 않습니다.',
  not_collected: '의존성 정보를 수집하지 않았습니다.',
  query_failed: '의존성 정보를 조회하지 못했습니다.',
}

export function historyText(item) {
  if (item.vulnerability_count) return `${item.vulnerability_count}개`
  return item.osv_status === 'no_known_vulnerabilities' ? '없음' : '미확인'
}

export function formatDate(value) {
  return value ? new Date(value).toLocaleDateString('ko-KR', { dateStyle: 'medium' }) : '미확인'
}

export function daysAgoIsOld(value) {
  return Boolean(value) && Date.now() - new Date(value).getTime() > 2 * 365 * 24 * 3600 * 1000
}
