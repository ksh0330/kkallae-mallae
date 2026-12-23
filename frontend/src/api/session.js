// 이 브라우저에 로그인한 사람. localStorage는 모든 탭이 함께 쓰므로, 다른 탭에서 바꾼 값도 바로 읽힌다.
export const AUTH_TOKEN_STORAGE_KEY = 'depverdict_auth_token'
const USER_STORAGE_KEY = 'depverdict_auth_user'

export const currentToken = () => localStorage.getItem(AUTH_TOKEN_STORAGE_KEY) || ''

// 지금 저장된 토큰의 사용자 id. 토큰과 짝이 맞지 않으면 누구인지 알 수 없으므로 null이다.
export function currentUserId() {
  try {
    const saved = JSON.parse(localStorage.getItem(USER_STORAGE_KEY))
    return saved?.id && saved.token === currentToken() ? saved.id : null
  } catch {
    return null
  }
}

export function rememberUser(token, id) {
  localStorage.setItem(USER_STORAGE_KEY, JSON.stringify({ token, id }))
}

// 사용자를 먼저 적는다. 다른 탭은 토큰이 바뀌었을 때 읽으므로 그때는 둘의 짝이 맞는다.
export function saveSession(token, id) {
  if (id) rememberUser(token, id)
  localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, token)
}

export function clearSession() {
  localStorage.removeItem(AUTH_TOKEN_STORAGE_KEY)
  localStorage.removeItem(USER_STORAGE_KEY)
}
