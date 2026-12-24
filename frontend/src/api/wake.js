import { ref } from 'vue'

// 무료 서버는 15분 동안 요청이 없으면 쉬고, 깨어나는 데 1분쯤 걸린다. 그동안 보낸 요청은 실패한다.
// 상태 확인 주소(GET /health/)만 되풀이해 부르고, 서버가 답한 뒤에 실제 요청을 보낸다.
export const wakeOptions = {
  isOn: Boolean(import.meta.env.PROD), // 개발 서버는 쉬지 않는다.
  url: '',
  awakeMs: 10 * 60 * 1000, // 마지막 답에서 이 시간이 지나면 쉬고 있을 수 있다.
  limitMs: 120 * 1000,
  tryMs: 30 * 1000,
  gapMs: 3000,
  noticeMs: 2500,
}

// 화면 위에 안내를 보여 줄지. 금방 답하면 보여 주지 않는다.
export const isWaking = ref(false)

let answeredAt = -Infinity
let waking = null

export function markAwake() {
  answeredAt = Date.now()
}

// 연결이 끊겼으면 전에 답한 적이 있어도 다시 확인한다.
export function markUnknown() {
  answeredAt = -Infinity
}

async function isAnswering() {
  try {
    return (await fetch(wakeOptions.url, { cache: 'no-store', signal: AbortSignal.timeout(wakeOptions.tryMs) })).ok
  } catch {
    return false
  }
}

async function poll() {
  const until = Date.now() + wakeOptions.limitMs
  const notice = setTimeout(() => (isWaking.value = true), wakeOptions.noticeMs)
  try {
    while (Date.now() < until) {
      if (await isAnswering()) {
        markAwake()
        return true
      }
      // 이 기기의 인터넷이 끊긴 것이면 기다려도 소용없다.
      if (globalThis.navigator?.onLine === false) return false
      await new Promise((resolve) => setTimeout(resolve, wakeOptions.gapMs))
    }
    return false
  } finally {
    clearTimeout(notice)
    isWaking.value = false
  }
}

// 서버가 답할 때까지 기다린다. 여러 요청이 함께 기다려도 확인은 한 번만 한다. 끝내 답이 없으면 false.
export function waitForServer() {
  if (!wakeOptions.isOn || Date.now() - answeredAt < wakeOptions.awakeMs) return Promise.resolve(true)
  waking ??= poll().finally(() => (waking = null))
  return waking
}
