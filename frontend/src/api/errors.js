// 표준 오류 응답 {error: {code, message, details}}를 화면에서 쓰기 쉬운 형태로 바꾼다.
export function parseApiError(error) {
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

function toFields(details) {
  return Object.fromEntries(
    Object.entries(details || {}).map(([name, messages]) => [name, [messages].flat().map(String)]),
  )
}
