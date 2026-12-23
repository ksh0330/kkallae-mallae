import { getProject } from '@/api/projects'

// 고른 버전을 적용하면 바뀌는 줄. 바꿀 줄의 버전만 바꾸고 주석, 순서, 환경 조건, extras는 그대로 둔다.
// 원문과 다르게 만들 위험이 있으면 만들지 않고 이유를 알린다. 저장은 서버가 같은 규칙으로 한다.
export class CannotApply extends Error {}

const NEWLINE = /(\r\n|\r|\n)/
// 이름[extras] | 버전 조건 | ; 환경 조건이나 # 주석
const REQUIREMENT = /^(\s*[A-Za-z0-9][\w.-]*\s*(?:\[[^\]]*\])?)\s*((?:\(?\s*[<>=!~][^;#]*?)?)(\s*;.*|\s+#.*|\s*)$/
const OUTDATED = '이 분석을 한 뒤에 의존성 파일이 변경되었습니다. 새 파일로 다시 분석하세요.'

// 바꿀 버전을 적용한 { content, lines }. lines는 확인 창에 보여줄 [{ before, after }]이고, 새로 넣는 줄은 before가 비어 있다.
export function applyVersions(content, changes, items) {
  if (/(^|\s)--hash[=\s]/m.test(content)) {
    throw new CannotApply('파일에 해시(--hash)가 있어 자동으로 변경할 수 없습니다. 변경된 버전을 복사해 해시와 함께 고쳐 주세요.')
  }
  if (/^\s*(-r|-c|--requirement|--constraint)\b/m.test(content)) {
    throw new CannotApply('다른 파일을 불러오는 줄이 있어 자동으로 변경할 수 없습니다. 변경된 버전을 복사해 직접 고쳐 주세요.')
  }
  if (changes.some((change) => change.environments)) {
    throw new CannotApply('운영체제마다 버전이 달라 자동으로 변경할 수 없습니다. 변경된 버전을 복사해 직접 고쳐 주세요.')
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
      throw new CannotApply(`${name}을 적은 줄을 자동으로 변경할 수 없습니다. 변경된 버전을 복사해 직접 고쳐 주세요.`)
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

// 분석에 쓴 파일들이 지금도 그대로인지 확인하고 그 파일들의 정보를 돌려준다.
export async function checkLatest(run) {
  const { data } = await getProject(run.project.id)
  const used = run.files.map((file) => file.dependency_file)
  const current = data.dependency_files.map((file) => file.id)
  if (current.length !== used.length || !used.every((id) => current.includes(id))) throw new CannotApply(OUTDATED)
  return data.dependency_files
}

// 파일별로 바뀌는 줄. 같은 패키지를 두 파일에 적었으면 둘 다 바꾸고, 어느 파일에도 없으면 새 줄로 더한다.
export function changedLines(files, changes, items) {
  if (changes.some((change) => change.environments)) applyVersions('', changes, [])
  const found = new Set()
  const lines = []
  for (const file of files) {
    const here = items
      .filter((item) => item.source.dependency_file === file.id)
      .map((item) => ({ ...item, line_number: item.source.line_number }))
    const changed = changes.filter((change) => here.some((item) => item.normalized_name === change.package))
    if (!changed.length) continue
    changed.forEach((change) => found.add(change.package))
    const name = files.length > 1 ? file.name : ''
    const edited = applyVersions(file.requirements_txt, changed, here).lines
    // 이미 그 버전인 줄은 보여주지 않는다.
    lines.push(...edited.filter((line) => line.before !== line.after).map((line) => ({ ...line, file: name })))
  }
  const added = changes.filter((change) => !found.has(change.package))
  return [...lines, ...added.map((change) => ({ file: '', before: '', after: `${change.package}==${change.to}` }))]
}

// 적용할 { versions, lines }
export async function planFile(run, changes) {
  const lines = changedLines(await checkLatest(run), changes, run.items)
  return { versions: Object.fromEntries(changes.map((change) => [change.package, change.to])), lines }
}
