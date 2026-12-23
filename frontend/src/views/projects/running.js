// 분석은 서버에서 끝까지 실행되므로, 새로고침해도 진행 중이었다는 것을 잠시 기억해 결과를 이어서 받는다.
const WAIT = 3 * 60 * 1000
// 서버와 사용자 컴퓨터의 시계 차이
const SKEW = 30 * 1000
const key = (projectId) => `depverdict_running_${projectId}`

function write(action) {
  try {
    action()
  } catch {
    // 저장소를 쓸 수 없는 브라우저에서는 새로고침한 뒤 이어서 보여주지 못한다.
  }
}

export const markRunning = (projectId) => write(() => sessionStorage.setItem(key(projectId), String(Date.now())))
export const clearRunning = (projectId) => write(() => sessionStorage.removeItem(key(projectId)))

// 아직 결과를 기다릴 만한 시작 시각. 없으면 0
export function runningSince(projectId) {
  let at = 0
  write(() => (at = Number(sessionStorage.getItem(key(projectId))) || 0))
  return Date.now() - at < WAIT ? at : 0
}

export const isFinished = (runs, since) => runs.some((run) => Date.parse(run.created_at) >= since - SKEW)
export const RUNNING_WAIT = WAIT
