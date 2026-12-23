// 서버와 같은 파일을 읽는다. 길이와 조합 수는 그 파일에서만 바꾼다.
import rules from '../../../../backend/accounts/signup_rules.json'

const { username, password } = rules
// 서버의 PasswordRuleValidator와 같은 구분
const KINDS = [/[A-Za-z]/, /[0-9]/, /[!-/:-@[-`{-~]/]

// 서버와 같이 이모지도 한 글자로 센다.
const lengthOf = (text) => [...text].length

export const USERNAME_MAX = username.max_length
export const PASSWORD_MAX = password.max_length
export const PASSWORD_HINT = `${password.min_length}자 이상, 영문, 숫자, 특수문자 중 ${password.min_kinds}가지 이상`

// 틀린 이유를 돌려준다. 문제가 없으면 빈 문자열이다. 빈 값과 최대 길이는 FormField가 확인한다.
export function checkUsername(name) {
  if (!/^[\p{L}\p{N}_.@+-]+$/u.test(name)) return '한글, 영문, 숫자와 . _ - @ + 기호만 쓸 수 있습니다.'
  return lengthOf(name) < username.min_length ? `${username.min_length}자 이상 입력해 주세요.` : ''
}

export function checkEmail(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) ? '' : '이메일 형식을 확인하세요. 예: name@example.com'
}

export function checkPassword(value) {
  const problems = []
  if (lengthOf(value) < password.min_length) problems.push(`${password.min_length}자 이상 입력해 주세요.`)
  if (KINDS.filter((kind) => kind.test(value)).length < password.min_kinds) {
    problems.push(`영문, 숫자, 특수문자 중 ${password.min_kinds}가지 이상을 섞어 주세요.`)
  }
  return problems.join(' ')
}
