// 올릴 의존성 파일에서 이름, 설명, Python 버전을 되는 만큼 읽어 만들기 입력란을 채운다. 없으면 빈 문자열.
const first = (text, pattern) => text.match(pattern)?.[1]?.trim() ?? ''

// 서버는 숫자 세 개만 받는다. 3.11처럼 짧게 적힌 것은 .0을 붙인다.
function fullVersion(value) {
  const [major, minor, patch = '0'] = value.split('.')
  return minor === undefined ? '' : `${major}.${minor}.${patch}`
}

const PYTHON = [
  /^\s*requires-python\s*=\s*["'][^0-9"']*(\d+\.\d+(?:\.\d+)?)/m, // pyproject.toml, uv.lock, pylock.toml
  /^\s*FROM\s+(?:--\S+\s+)?python:(\d+\.\d+(?:\.\d+)?)/im, // Dockerfile
  /^\s*-\s*python\s*[=>~]+\s*(\d+\.\d+(?:\.\d+)?)/m, // environment.yml
  /"python(?:_full)?_version"\s*:\s*"(\d+\.\d+(?:\.\d+)?)"/, // Pipfile.lock
  /^\s*python-versions\s*=\s*["'][^0-9"']*(\d+\.\d+(?:\.\d+)?)["',]/m, // poetry.lock metadata
]

// [project]나 [tool.poetry] 표의 내용
const table = (text) =>
  text.split(/^(?=\[)/m).find((part) => /^\[(project|tool\.poetry)\]/.test(part)) ?? ''

export function readProjectInfo(filename, text) {
  const name = filename.toLowerCase()
  const info = { name: '', description: '', python_version: '' }
  const version = PYTHON.map((pattern) => first(text, pattern)).find(Boolean)
  if (version) info.python_version = fullVersion(version)
  if (name === 'pyproject.toml') {
    info.name = first(table(text), /^name\s*=\s*["']([^"'\n]+)["']/m)
    info.description = first(table(text), /^description\s*=\s*["']([^"'\n]+)["']/m)
  } else if (/\.ya?ml$/.test(name)) {
    info.name = first(text, /^name:\s*["']?([^"'\n#]+)/m)
  }
  return { ...info, name: info.name.slice(0, 100), description: info.description.slice(0, 1000) }
}
