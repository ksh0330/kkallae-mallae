// 스크롤 위치(t)를 블록 자세로 바꾼다. t는 이야기 구역이 화면 맨 위에 닿은 뒤 내려간 거리(화면 높이 단위)다.
// 위치는 그림 크기에 대한 %이고, 방향은 블록 그림의 원근에 맞춘 값이다. 같은 t는 항상 같은 자세라 스크롤을 올리면 되돌아간다.
const GROUND = 25.8 // requests가 맨 위 칸에서 바닥까지 내려오는 거리

export const STORY_LENGTH = 4.4 // 구역 전체 높이 (화면 높이 단위)
export const STEP_STARTS = [-Infinity, 0.6, 2.35]
// 동작 줄이기 설정에서 장면마다 멈춰 보여줄 위치
export const STEP_POSES = [0.35, 2.13, 3.2]

const clamp = (value) => Math.min(Math.max(value, 0), 1)
const part = (t, from, to) => clamp((t - from) / (to - from))
const mix = (from, to, amount) => from + (to - from) * amount
const slide = (x) => 1 - (1 - x) ** 3
const smooth = (x) => x * x * (3 - 2 * x)
// 떨어져 바닥에 닿고 한 번 살짝 튄다.
const fall = (x) => (x < 0.72 ? (x / 0.72) ** 2 : 1 - 0.05 * Math.sin(((x - 0.72) / 0.28) * Math.PI))

function place(x, y, { scale = 1, turn = 0, opacity = 1 } = {}) {
  return { transform: `translate(${x.toFixed(3)}%, ${y.toFixed(3)}%) rotate(${turn.toFixed(2)}deg) scale(${scale.toFixed(4)})`, opacity }
}

// 오른쪽에서 미끄러져 들어온다.
const fromRight = (amount) => place(mix(100, 0, amount), mix(-15.4, 0, amount), { turn: mix(5, 0, amount) })
// 앞쪽(화면 아래)에서 밀려 들어온다. pull은 다시 앞으로 빠져나온 정도다.
const fromFront = (amount, pull = 0) =>
  place(mix(36, 0, amount) - 1.6 * pull, mix(78, 0, amount) + 5.4 * pull, {
    scale: mix(1.3, 1, amount) + 0.025 * pull,
    turn: mix(-6, 0, amount),
  })

export function poseAt(t) {
  const drop = fall(part(t, -0.45, 0.2))
  const lift = smooth(part(t, 0.55, 0.95))
  const land = fall(part(t, 1.75, 2.1))
  const idna = slide(part(t, 0.75, 1.15))
  const charset = slide(part(t, 0.9, 1.3))
  const certifi = slide(part(t, 1.15, 1.55))
  const urllib3 = slide(part(t, 1.35, 1.75))
  const alert = smooth(part(t, 2.4, 2.7))
  const pull = smooth(part(t, 2.55, 3))

  const onGround = mix(-120, GROUND, drop)
  const lifted = mix(onGround, -15, lift)
  return {
    // 바닥에 닿아 있는 블록이 있을 때만 그림자가 생긴다.
    shadow: { opacity: Math.max(drop ** 4 * (1 - lift), ((idna + charset) / 2) ** 4) },
    charset: fromRight(charset),
    idna: fromFront(idna),
    certifi: fromRight(certifi),
    urllib3: fromFront(urllib3, pull),
    urllib3Alert: { ...fromFront(urllib3, pull), opacity: alert },
    requests: place(0, mix(lifted, 0, land), {
      scale: mix(0.965, 1, lift),
      turn: mix(-7, 0, clamp(drop * 1.1)) + 2 * Math.sin(lift * Math.PI),
    }),
  }
}

// 문구 한 줄의 자세. 앞 문구가 위로 다 빠진 뒤 다음 문구가 아래에서 한 줄씩 올라와 서로 겹치지 않는다.
export function textAt(t, step, line) {
  const start = step === 0 ? -0.5 : STEP_STARTS[step]
  const end = STEP_STARTS[step + 1] ?? STORY_LENGTH + 1
  const enter = slide(part(t, start + line * 0.05, start + line * 0.05 + 0.18))
  const leave = smooth(part(t, end - 0.2 + line * 0.03, end - 0.06 + line * 0.03))
  return {
    opacity: enter * (1 - leave),
    transform: `translateY(${(mix(48, 0, enter) - 40 * leave).toFixed(2)}px)`,
  }
}
