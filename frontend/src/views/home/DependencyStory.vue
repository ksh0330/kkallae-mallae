<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { poseAt, STEP_POSES, STEP_STARTS, STORY_LENGTH, textAt } from './storyMotion'

// 예시의 패키지 관계와 취약점은 PyPI와 OSV에서 확인한 값이다 (2026-12-22, requests 2.34.2, urllib3 2.5.0은 2.8.0에서 모두 수정).
const steps = [
  { title: ['AI가 requests를', '써 보라고 합니다'], text: ['웹에서 자료를 가져올 때', '많이 쓰는 Python 패키지입니다.'] },
  { title: ['설치했더니 네 개가', '같이 깔렸습니다'], text: ['requests가 작동하려면 인터넷 연결과', '인증서 확인을 맡는 패키지도 필요합니다.'] },
  { title: ['urllib3에서', '취약점이 발견됐습니다'], text: ['2.5.0 버전에 알려진 보안 결함이 있어,', '2.8.0으로 변경해 해결했습니다.'] },
]
// 뒤에서 앞으로 겹치는 순서
const layers = [
  { name: 'shadow', file: 'shadow' },
  { name: 'charset', file: 'charset-normalizer' },
  { name: 'idna', file: 'idna' },
  { name: 'certifi', file: 'certifi' },
  { name: 'urllib3', file: 'urllib3' },
  { name: 'urllib3Alert', file: 'urllib3-alert' },
  { name: 'requests', file: 'requests' },
]

const story = ref(null)
const position = ref(-1)
const pose = computed(() => poseAt(position.value))
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)')
let current = null
let frame = 0
let lastTime = 0

function update(time) {
  frame = 0
  const { top } = story.value.getBoundingClientRect()
  const target = Math.min(Math.max(-top / window.innerHeight, -1), STORY_LENGTH)
  if (reducedMotion.matches) {
    current = null
    position.value = STEP_POSES[STEP_STARTS.findLastIndex((start) => target >= start)]
    return
  }
  // 마우스 휠은 한 번에 크게 움직이므로 블록은 조금 늦게 부드럽게 따라간다.
  const elapsed = lastTime ? Math.min((time - lastTime) / 1000, 0.05) : 0.016
  current = current === null ? target : current + (target - current) * (1 - Math.exp(-9 * elapsed))
  if (Math.abs(target - current) < 0.001) current = target
  position.value = current
  lastTime = current === target ? 0 : time
  if (current !== target) requestUpdate()
}
function requestUpdate() {
  frame ||= requestAnimationFrame(update)
}

onMounted(() => {
  requestUpdate()
  window.addEventListener('scroll', requestUpdate, { passive: true })
  window.addEventListener('resize', requestUpdate)
  reducedMotion.addEventListener('change', requestUpdate)
})
onBeforeUnmount(() => {
  cancelAnimationFrame(frame)
  window.removeEventListener('scroll', requestUpdate)
  window.removeEventListener('resize', requestUpdate)
  reducedMotion.removeEventListener('change', requestUpdate)
})
</script>

<template>
  <section
    ref="story"
    class="story"
    :style="{ height: `${STORY_LENGTH * 100}svh` }"
    aria-label="패키지 하나를 추가할 때 생기는 일"
  >
    <div class="story__stage">
      <div class="story__scene">
        <img
          v-for="{ name, file } in layers"
          :key="name"
          :src="`/images/home-block-${file}.webp`"
          :style="pose[name]"
          width="1296"
          height="1152"
          alt=""
          fetchpriority="low"
        />
      </div>
      <ol>
        <li v-for="(step, index) in steps" :key="index" class="story__step">
          <h2 class="home-title">
            <span v-for="(line, number) in step.title" :key="line" :style="textAt(position, index, number)">{{ line + ' ' }}</span>
          </h2>
          <p class="lines" :style="textAt(position, index, 2)">
            <span v-for="line in step.text" :key="line">{{ line + ' ' }}</span>
          </p>
        </li>
      </ol>
    </div>
  </section>
</template>

<style scoped>
.story { position: relative; }
.story__stage { position: sticky; top: 0; height: 100svh; overflow: hidden; background: linear-gradient(#d6dcf3 35%, #eef1ff); }

/* 기본: 글은 위, 블록은 아래 */
.story__scene { position: absolute; bottom: 0; left: 50%; height: min(62%, 88vw); aspect-ratio: 9 / 8; transform: translateX(-50%); }
.story__scene img { position: absolute; inset: 0; width: 100%; height: 100%; will-change: transform; }
.story__step {
  position: absolute; inset: 0; display: grid; align-content: start; gap: 20px;
  padding: 11svh clamp(24px, 6vw, 110px) 0; font-size: var(--fs-lead);
}
.story__step .home-title span { display: block; }

/* 헤더가 위에 붙어 있는 너비에서는 그만큼 내린다 */
@media (min-width: 768px) { .story__step { padding-top: calc(64px + 7svh); } }

/* 옆으로 넓은 화면: 글은 왼쪽, 블록은 오른쪽 */
@media (min-aspect-ratio: 5/4) {
  .story__scene { right: 1vw; bottom: auto; left: auto; top: calc(50% + 32px); height: min(100% - 72px, 52vw); transform: translateY(-50%); }
  .story__step { align-content: center; padding-top: 0; }
  .story__step .home-title { font-size: min(4vw, 48px); }
}
</style>
