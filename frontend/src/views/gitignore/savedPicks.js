// 새로고침해도 고른 항목을 이어서 보여 준다. 이 탭의 sessionStorage에만 두고 항목, 프로젝트 번호, 패키지 이름, 가상환경 폴더 이름, 환경 변수 이름만 적는다.
const KEY = 'gitignore:picks'
const EMPTY = { projectId: '', picked: [], reasons: {}, packages: [], venv: '', presets: [], envAdd: [], envRemove: [] }

function clearPicks() {
  try {
    sessionStorage.removeItem(KEY)
  } catch {
    // 저장소를 쓸 수 없으면 남은 것도 없다.
  }
}

// owner: 지금 로그인한 사용자 id, 로그인하지 않았으면 null
export function readPicks(owner) {
  try {
    const saved = JSON.parse(sessionStorage.getItem(KEY))
    if (!saved) return EMPTY
    // 로그인하기 전에 고른 것은 로그인한 뒤에도 쓴다. 다른 계정이 고른 것은 지운다.
    if (saved.owner !== null && saved.owner !== owner) {
      clearPicks()
      return EMPTY
    }
    return { ...EMPTY, ...saved.picks }
  } catch {
    return EMPTY
  }
}

export function savePicks(owner, picks) {
  if (!picks.picked.length && !picks.projectId && !picks.venv && !picks.presets.length && !picks.envAdd.length) {
    clearPicks()
    return
  }
  try {
    sessionStorage.setItem(KEY, JSON.stringify({ owner, picks }))
  } catch {
    // 저장하지 못해도 지금 화면에서는 그대로 쓸 수 있다.
  }
}
