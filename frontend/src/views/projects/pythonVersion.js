// 서버의 validate_python_version과 같은 형식
export function checkPythonVersion(value) {
  return /^(0|[1-9]\d*)(\.(0|[1-9]\d*)){2}$/.test(value)
    ? ''
    : '3.11.9처럼 숫자 세 개로 입력하세요. 터미널에 python --version을 입력하면 나옵니다.'
}
