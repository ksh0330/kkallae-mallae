// 서버가 다시 확인하므로 여기서는 흔한 실수만 거른다. 문제가 없으면 빈 문자열을 돌려준다.
const rule = (pattern, message) => (value) => (pattern.test(value) ? '' : message)

export const checkPackage = rule(
  /^[A-Za-z0-9]([\w.-]*[A-Za-z0-9])?$/,
  'requests처럼 pip install 뒤에 쓰는 영문 이름을 입력하세요.',
)
export const checkPackageVersion = rule(/^v?\d[\w.!+-]*$/i, '2.32.0처럼 버전 번호만 입력하세요.')
export const checkVulnerability = rule(
  /^(GHSA|PYSEC|MAL|OSV)-\S+$/,
  'GHSA나 PYSEC으로 시작하는 번호를 입력하세요. 점검 결과나 패키지 화면의 취약점 링크에 있습니다.',
)
export const checkPythonVersion = rule(/^3\.\d{1,2}(\.\d{1,2})?$/, '3.11 또는 3.11.9처럼 입력하세요.')
