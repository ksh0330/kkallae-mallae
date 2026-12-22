<script setup>
import { onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { poseAt, STEP_POSES, STEP_STARTS, STORY_LENGTH } from './storyMotion'

// 예시의 패키지 관계와 취약점은 PyPI와 OSV에서 확인한 값이다 (2026-12-22, requests 2.34.2, urllib3 2.5.0은 2.8.0에서 모두 수정).
const steps = [
  { title: 'AI가 requests를\n추천했습니다', text: '인터넷에서 자료를 받아올 때 쓰는 Python 패키지입니다.' },
  { title: '설치하면 네 개가\n더 따라옵니다', text: '인터넷 연결, 인증서 확인처럼 일을 나눠 맡은 패키지들입니다.' },
  { title: '그중 하나에\n보안 문제가 있습니다', text: 'urllib3 2.5.0에는 알려진 취약점이 있습니다. 2.8.0에서 고쳐졌습니다.' },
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
const active = ref(0)
const pose = shallowRef(poseAt(-1))
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)')
let current = null
let frame = 0
let lastTime = 0

function update(time) {
  frame = 0
  const { top } = story.value.getBoundingClientRect()
  const target = Math.min(Math.max(-top / window.innerHeight, -1), STORY_LENGTH)
  active.value = STEP_STARTS.findLastIndex((start) => target >= start)
  if (reducedMotion.matches) {
    current = null
    pose.value = poseAt(STEP_POSES[active.value])
    return
  }
  // 마우스 휠은 한 번에 크게 움직이므로 블록은 조금 늦게 부드럽게 따라간다.
  const elapsed = lastTime ? Math.min((time - lastTime) / 1000, 0.05) : 0.016
  current = current === null ? target : current + (target - current) * (1 - Math.exp(-9 * elapsed))
  if (Math.abs(target - current) < 0.001) current = target
  pose.value = poseAt(current)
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
        <li v-for="(step, index) in steps" :key="step.title" class="story__step" :class="{ 'is-on': index === active }">
          <h2 class="home-title">{{ step.title }}</h2>
          <p>{{ step.text }}</p>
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
  padding: 11svh clamp(24px, 6vw, 110px) 0; opacity: 0; font-size: clamp(18px, 1.7vw, 24px);
}
.story__step.is-on { opacity: 1; }
.story__step p { max-width: 22em; }
.story__step .home-title { white-space: pre-line; }

/* 헤더가 위에 붙어 있는 너비에서는 그만큼 내린다 */
@media (min-width: 768px) { .story__step { padding-top: calc(64px + 7svh); } }

/* 옆으로 넓은 화면: 글은 왼쪽, 블록은 오른쪽 */
@media (min-aspect-ratio: 8/5) {
  .story__scene { right: 1vw; bottom: auto; left: auto; top: calc(50% + 32px); height: min(100% - 72px, 52vw); transform: translateY(-50%); }
  .story__step { align-content: center; padding-top: 0; }
  .story__step .home-title { font-size: min(4vw, 76px); }
  .story__step p { max-width: 15em; }
}
@media (prefers-reduced-motion: no-preference) {
  .story__step { transition: opacity 0.35s; }
}
</style>
