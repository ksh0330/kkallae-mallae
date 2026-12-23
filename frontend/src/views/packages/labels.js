// 카탈로그 상태를 화면 문구로 바꾼다. 조회 실패를 '취약점 없음'으로 보이지 않게 한다.
export const SECURITY = {
  affected: { text: '취약점 있음', tone: 'block' },
  unknown: { text: '미확인', tone: 'unknown' },
  no_known_vulnerabilities: { text: '알려진 취약점 미발견', tone: 'pass' },
}

export const INSTALL = {
  resolved: { text: '같이 설치 가능', tone: 'pass' },
  conflict: { text: '같이 설치 불가', tone: 'block' },
  unknown: { text: '계산하지 못함', tone: 'unknown' },
}

export const DEPENDENCY_NOTE = {
  collected: '최신 버전에는 같이 설치해야 하는 패키지가 없습니다.',
  not_provided: 'PyPI에 같이 설치되는 패키지 정보가 없습니다.',
  not_collected: '같이 설치되는 패키지 정보를 수집하지 않았습니다.',
  query_failed: '같이 설치되는 패키지 정보를 가져오지 못했습니다.',
}

export function historyText(item) {
  if (item.vulnerability_count) return `${item.vulnerability_count}개`
  return item.osv_status === 'no_known_vulnerabilities' ? '미발견' : '미확인'
}

// 이력은 지난 버전까지 합친 수라서 있어도 '차단' 색을 쓰지 않는다.
export function historyTone(item) {
  if (item.vulnerability_count) return 'review'
  return item.osv_status === 'no_known_vulnerabilities' ? 'pass' : 'unknown'
}

export function formatDate(value) {
  return value ? new Date(value).toLocaleDateString('ko-KR', { dateStyle: 'medium' }) : '미확인'
}

export function daysAgoIsOld(value) {
  return Boolean(value) && Date.now() - new Date(value).getTime() > 2 * 365 * 24 * 3600 * 1000
}

// 패키지 목록의 마지막 검색어와 쪽
export const LAST_QUERY = 'package-list-query'

// 영어 이름 뒤의 '을/를'. 받침으로 읽는 끝소리(l, m, n, ng, 숫자)만 '을'을 붙인다.
export const objectParticle = (name) => (/(?:[lmn013678]|ng)$/i.test(name) ? '을' : '를')
