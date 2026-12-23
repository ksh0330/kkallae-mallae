import { getProject, recommendPins } from '@/api/projects'

// 고른 버전을 새 의존성 파일로 만든다. 바꿀 줄의 버전만 바꾸고 주석, 순서, 환경 조건, extras는 그대로 둔다.
// 원문과 다르게 만들 위험이 있으면 만들지 않고 이유를 알린다.
export class CannotApply extends Error {}

const NEWLINE = /(\r\n|\r|\n)/
// 이름[extras] | 버전 조건 | ; 환경 조건이나 # 주석
const REQUIREMENT = /^(\s*[A-Za-z0-9][\w.-]*\s*(?:\[[^\]]*\])?)\s*((?:\(?\s*[<>=!~][^;#]*?)?)(\s*;.*|\s+#.*|\s*)$/
const OUTDATED = '이 분석을 한 뒤에 의존성 파일이 바뀌었습니다. 최신 파일로 다시 분석하세요.'

async function sha256(text) {
  // 보안 연결(https나 localhost)이 아니면 브라우저가 해시 기능을 주지 않는다.
  if (!globalThis.crypto?.subtle) return null
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text))
  return [...new Uint8Array(digest)].map((byte) => byte.toString(16).padStart(2, '0')).join('')
}

// 추천 API는 버전을 고정한 파일 전체를 돌려준다. 고정한 줄을 분석에 저장된 원래 줄로 되돌린다.
export function restoreLines(content, recommendations, items) {
  const parts = content.split(NEWLINE)
  for (const { line_number: number, version } of recommendations) {
    if (!version) continue
    parts[(number - 1) * 2] = items.find((item) => item.line_number === number)?.raw_line ?? ''
  }
  return parts.join('')
}

// 바꿀 버전을 적용한 { content, lines }. lines는 확인 창에 보여줄 [{ before, after }]이고, 새로 넣는 줄은 before가 비어 있다.
export function applyVersions(content, changes, items) {
  if (/(^|\s)--hash[=\s]/m.test(content)) {
    throw new CannotApply('파일에 해시(--hash)가 있어 자동으로 바꿀 수 없습니다. 바뀐 버전을 복사해 해시와 함께 고쳐 주세요.')
  }
  if (/^\s*(-r|-c|--requirement|--constraint)\b/m.test(content)) {
    throw new CannotApply('다른 파일을 불러오는 줄이 있어 자동으로 바꿀 수 없습니다. 바뀐 버전을 복사해 직접 고쳐 주세요.')
  }
  if (changes.some((change) => change.environments)) {
    throw new CannotApply('운영체제마다 버전이 달라 자동으로 바꿀 수 없습니다. 바뀐 버전을 복사해 직접 고쳐 주세요.')
  }
  const parts = content.split(NEWLINE)
  const newline = parts[1] ?? '\n'
  const lines = []
  const added = []
  for (const { package: name, to } of changes) {
    const found = items.filter((item) => item.normalized_name === name)
    if (!found.length) {
      added.push(`${name}==${to}`)
      continue
    }
    const index = (found[0].line_number - 1) * 2
    const before = parts[index]
    const match = before?.match(REQUIREMENT)
    if (found.length > 1 || !match || before.endsWith('\\')) {
      throw new CannotApply(`${name}을 적은 줄을 자동으로 바꿀 수 없습니다. 바뀐 버전을 복사해 직접 고쳐 주세요.`)
    }
    const after = `${match[1].trimEnd()}==${to}${match[3]}`
    parts[index] = after
    lines.push({ before: before.trim(), after: after.trim() })
  }
  let next = parts.join('')
  if (added.length) {
    if (next && !/[\r\n]$/.test(next)) next += newline
    next += added.map((line) => line + newline).join('')
  }
  return { content: next, lines: [...lines, ...added.map((after) => ({ before: '', after }))] }
}

// 분석에 쓴 파일이 지금도 최신인지 확인하고 최신 파일의 정보를 돌려준다.
export async function checkLatest(run) {
  const { data } = await getProject(run.project.id)
  const latest = data.latest_dependency_file
  if (latest?.id !== run.dependency_file) throw new CannotApply(OUTDATED)
  return latest
}

// 원문을 받아 서버가 기록한 해시와 같은지 확인한 뒤 버전을 바꾼다.
export async function planFile(run, changes) {
  const latest = await checkLatest(run)
  const { data } = await recommendPins(run.project.id, run.dependency_file, { useAi: false })
  const original = restoreLines(data.requirements_txt ?? '', data.recommendations, run.items)
  if ((await sha256(original)) !== latest.content_sha256) {
    throw new CannotApply('원래 파일의 내용을 그대로 옮길 수 없어 자동으로 바꾸지 않았습니다. 바뀐 버전을 복사해 직접 고쳐 주세요.')
  }
  return applyVersions(original, changes, run.items)
}
