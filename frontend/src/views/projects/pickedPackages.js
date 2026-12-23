// 패키지 이름을 적은 글을 나누고, 새 프로젝트에서 고른 패키지를 추가 요청이 끝날 때까지 기억한다.

const NAME = /^([A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?)(\[[A-Za-z0-9._,-]+\])?((?:[<>=!~]=?|===)[^\s;@]+)?$/
const INSTALL = /^(?:[$>]\s*)?(?:(?:python3?|py)\s+-m\s+)?(?:uv\s+)?pip3?\s+install\s+/i

export const normalizeName = (name) => name.toLowerCase().replace(/[-_.]+/g, '-')

export const packageKey = (requirement) => normalizeName(requirement.trim().match(/^[A-Za-z0-9._-]*/)[0])

// 'pip install a b>=1'이나 'a, b'를 나눈다. 읽을 수 없는 것이 하나라도 있으면 null
export function splitPackages(text) {
  const words = text.trim().replace(INSTALL, '').split(/[\s,]+(?=[A-Za-z0-9])/).map((word) => word.trim()).filter(Boolean)
  return words.length && words.every((word) => NAME.test(word)) ? words : null
}

// 자동완성으로 찾을 말. 버전 조건이나 여러 패키지를 적고 있으면 빈 문자열
export function searchText(text) {
  const word = text.trim().replace(INSTALL, '')
  return /[<>=!~[\];@/\\]/.test(word) || word.startsWith('-') ? '' : word
}

// 팀 기준 안내문(AGENTS.md)의 패키지 목록에서 이름만 읽는다. 의존성 파일의 패키지를 모두 담은 응답이다.
export const packagesInBaseline = (content) =>
  [...content.matchAll(/^- `([a-z0-9-]+)[^`]*`/gm)].map(([, name]) => name)

const compact = (requirement) => requirement.toLowerCase().replace(/\s+/g, '')

// 이미 올린 요청인지. 버전까지 정해 올리는 것은 버전이 같고 아직 결정하지 않은 요청만 같은 것으로 본다.
export const isRequested = (requirement, requests) =>
  requests.some((request) =>
    request.status !== 'cancelled' &&
    packageKey(request.requirement) === packageKey(requirement) &&
    (!/[<>=~]/.test(requirement) || (request.status === 'pending' && compact(request.requirement) === compact(requirement))))

// 버전을 바꾸자는 요청 한 줄. 파일에 있던 환경 조건은 그대로 둔다.
// 같은 패키지가 여러 줄이면 한 줄로 합쳐지므로 null을 돌려준다.
export function versionRequest(name, version, items) {
  const lines = items.filter((item) => item.normalized_name === normalizeName(name))
  // 승인하면 적힌 파일을 모두 바꾼다. 줄마다 설치 조건이 다르면 한 줄로 요청할 수 없다.
  if (new Set(lines.map((item) => item.environment_marker || '')).size > 1) return null
  const marker = lines[0]?.environment_marker
  return `${name}==${version}${marker ? ` ; ${marker}` : ''}`
}

const storageKey = (projectId) => `depverdict_picked_${projectId}`

// [{ requirement, purpose, isSent }]. 새로고침해도 남은 요청을 이어서 올릴 수 있게 한다.
export function loadPicked(projectId) {
  try {
    const items = JSON.parse(sessionStorage.getItem(storageKey(projectId)))
    return Array.isArray(items) ? items : []
  } catch {
    return []
  }
}

export function savePicked(projectId, items) {
  try {
    if (items.length) sessionStorage.setItem(storageKey(projectId), JSON.stringify(items))
    else sessionStorage.removeItem(storageKey(projectId))
  } catch {
    // 저장소를 쓸 수 없는 브라우저에서는 새로고침한 뒤 이어서 올릴 수 없다.
  }
}
