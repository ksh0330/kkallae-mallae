// 표준 오류 응답 {error: {code, message, details}}를 화면에서 쓰기 쉬운 형태로 바꾼다.
export function parseApiError(error) {
  // 보내기 전에 화면이 멈춘 요청
  if (error?.notice) return { status: null, code: error.code, message: error.notice, fields: {} }
  const status = error?.response?.status ?? null
  const body = error?.response?.data?.error
  if (body?.message) {
    return { status, code: body.code, message: body.message, fields: toFields(body.details) }
  }
  const message = status
    ? '요청을 처리하지 못했습니다. 잠시 후 다시 시도하세요.'
    : '서버에 연결하지 못했습니다. 잠시 후 다시 시도하세요.'
  return { status, code: '', message, fields: {} }
}

// 응답을 기다리다 포기한 경우. 서버의 작업은 끝났을 수 있다.
export const isTimeout = (error) => error?.code === 'ECONNABORTED'

function toFields(details) {
  return Object.fromEntries(
    Object.entries(details || {}).map(([name, messages]) => [name, [messages].flat().map(String)]),
  )
}
