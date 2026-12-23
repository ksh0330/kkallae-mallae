// 상세 화면에서 돌아왔을 때 보던 목록과 고른 프로젝트를 되살린다.

// 새로고침하면 사라져도 되는 값이라 메모리에만 둔다.
let list = null

export function saveList(path, data) {
  list = { path, data, top: window.scrollY }
}

export const savedList = (path) => (list?.path === path ? list : null)

// 같은 탭에서 다른 사람이 로그인하면 쓰지 않도록 사용자 id를 함께 둔다.
const key = (kind) => `package-project:${kind}`

export function saveProject(kind, userId, projectId) {
  sessionStorage.setItem(key(kind), JSON.stringify({ userId, projectId }))
}

export function savedProject(kind, userId) {
  const saved = JSON.parse(sessionStorage.getItem(key(kind)) || 'null')
  return userId && saved?.userId === userId ? saved.projectId : ''
}
