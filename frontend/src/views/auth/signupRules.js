// 서버와 같은 파일을 읽는다. 길이와 조합 수는 그 파일에서만 바꾼다.
import rules from '../../../../backend/accounts/signup_rules.json'

const { username, password } = rules
// 서버의 PasswordRuleValidator와 같은 구분
const KINDS = [/[A-Za-z]/, /[0-9]/, /[!-/:-@[-`{-~]/]

// 서버와 같이 이모지도 한 글자로 센다.
const lengthOf = (text) => [...text].length

export const USERNAME_MAX = username.max_length
export const USERNAME_HINT = `${username.min_length}~${username.max_length}자. 한글, 영문, 숫자와 . _ - @ + 기호. 로그인할 때 쓰고, 팀원에게도 보입니다.`
export const PASSWORD_HINT = `${password.min_length}자 이상, 영문·숫자·특수문자 중 ${password.min_kinds}가지 이상. 흔한 비밀번호나 사용자명과 비슷한 것은 쓸 수 없습니다.`

function checkUsername(value) {
  const name = value.trim()
  if (!name) return ['사용자명을 입력하세요.']
  const problems = []
  if (lengthOf(name) < username.min_length) problems.push(`사용자명은 ${username.min_length}자 이상이어야 합니다.`)
  if (lengthOf(name) > username.max_length) problems.push(`사용자명은 ${username.max_length}자 이하여야 합니다.`)
  if (!/^[\p{L}\p{N}_.@+-]+$/u.test(name)) problems.push('한글, 영문, 숫자와 . _ - @ + 기호만 쓸 수 있습니다.')
  return problems
}

function checkEmail(value) {
  const email = value.trim()
  if (!email) return ['이메일을 입력하세요.']
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) ? [] : ['이메일 형식을 확인하세요. 예: name@example.com']
}

function checkPassword(value) {
  if (!value) return ['비밀번호를 입력하세요.']
  const problems = []
  if (lengthOf(value) < password.min_length) problems.push(`비밀번호는 ${password.min_length}자 이상이어야 합니다.`)
  if (lengthOf(value) > password.max_length) problems.push(`비밀번호는 ${password.max_length}자 이하여야 합니다.`)
  if (KINDS.filter((kind) => kind.test(value)).length < password.min_kinds) {
    problems.push(`영문, 숫자, 특수문자 중 ${password.min_kinds}가지 이상을 섞어 주세요.`)
  }
  return problems
}

function checkConfirm(form) {
  if (!form.password_confirm) return ['비밀번호를 한 번 더 입력하세요.']
  return form.password === form.password_confirm ? [] : ['비밀번호가 일치하지 않습니다.']
}

// 항목별 오류 문구. 문제가 없는 항목은 빈 배열이다.
export function checkSignup(form) {
  return {
    username: checkUsername(form.username),
    email: checkEmail(form.email),
    password: checkPassword(form.password),
    password_confirm: checkConfirm(form),
  }
}
