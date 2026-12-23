import { formatSize } from '@/composables/formatSize'

// 올릴 수 있는 의존성 파일. 지원 형식을 안내하는 화면과 업로드는 모두 이 값을 쓴다.
// 형식을 정하는 이름은 서버의 projects/importers, 크기는 projects/validators.py와 같다. 줄 수와 내용은 서버가 확인한다.
export const DEPENDENCY_FILE = { name: 'requirements.txt' }

const KB = 1024
const LOCK = { maxBytes: 2 * KB * KB }

export const FILE_FORMATS = [
  { name: 'requirements.txt', reads: '이름이 .txt로 끝나는 파일', matches: /\.txt$/ },
  { name: 'pyproject.toml', reads: '기본 의존성', matches: /^pyproject\.toml$/ },
  { name: 'uv.lock', reads: '기본 설치 패키지', matches: /^uv\.lock$/, ...LOCK },
  { name: 'poetry.lock', reads: '기본 설치 패키지', matches: /^poetry\.lock$/, ...LOCK },
  { name: 'Pipfile.lock', reads: '기본 설치 패키지', matches: /^pipfile\.lock$/, ...LOCK },
  { name: 'pylock.toml', reads: '기본 설치 패키지', matches: /^pylock(\.[^.]+)?\.toml$/, ...LOCK },
  { name: 'pdm.lock', reads: '기본 설치 패키지', matches: /^pdm\.lock$/, ...LOCK },
  { name: 'environment.yml', reads: 'pip으로 설치하는 패키지만', matches: /\.ya?ml$/ },
  { name: 'Dockerfile', reads: 'Python 버전과 pip install로 설치하는 패키지', matches: /^dockerfile(\..*)?$|\.dockerfile$/ },
]

// 올리는 칸 아래에 묶어 보여 주는 이름
export const FILE_GROUPS = [
  { label: '목록 파일', names: ['requirements.txt', 'pyproject.toml', 'environment.yml', 'Dockerfile'] },
  { label: 'lock 파일', names: ['uv.lock', 'poetry.lock', 'Pipfile.lock', 'pylock.toml', 'pdm.lock'] },
]

export const FILE_HINT = '100KB까지(lock 파일은 2MB까지), 패키지는 99개까지'

// 서버에 보내기 전에 알 수 있는 문제. 없으면 빈 문자열.
export function findFileProblem({ name, size }) {
  const format = FILE_FORMATS.find(({ matches }) => matches.test(name.toLowerCase()))
  if (!format) return `지원하지 않는 파일입니다. 아래의 올릴 수 있는 파일을 확인하세요. 고른 파일: ${name}`
  if (!size) return `내용이 없는 파일입니다. 고른 파일: ${name}`
  const limit = format.maxBytes ?? 100 * KB
  return size > limit ? `${format.name}은 ${formatSize(limit)}까지 올릴 수 있습니다. 고른 파일은 ${formatSize(size)}입니다.` : ''
}

// 의존성 파일이 생긴 방법
const SOURCES = {
  upload: { icon: 'upload', text: '파일 업로드' },
  request: { icon: 'check', text: '추가 요청 승인' },
  version: { icon: 'refresh', text: '버전 변경' },
  restore: { icon: 'clock', text: '지난 파일로 되돌림' },
}
export const fileSource = (source) => SOURCES[source] ?? SOURCES.upload

// 분석에서 빠진 패키지도 막대에 넣어, 읽은 것만으로 문제가 없어 보이지 않게 한다.
export const unreadSegment = (file) => ({ tone: 'unknown', label: '파일에서 읽지 못함', count: unreadPackages(file).length })

// 분석에서 빠진, 실제로 설치되는 패키지
export const unreadPackages = (file) => (file?.unread ?? []).filter((entry) => entry.is_package)
