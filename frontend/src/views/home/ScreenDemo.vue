<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'

// 실제 서비스에서 requests를 추가 요청하는 과정을 녹화한 화면이다 (2026-12-22, 판정을 기다리는 시간만 줄임).
const isPhone = window.matchMedia('(max-width: 767px)').matches
const file = isPhone ? 'home-demo-mobile' : 'home-demo'
const [width, height] = isPhone ? [780, 1200] : [1600, 1120]

const video = ref(null)
const isPlaying = ref(false)
// 사용자가 멈췄거나 동작 줄이기를 켰으면 저절로 재생하지 않는다.
let isHeld = window.matchMedia('(prefers-reduced-motion: reduce)').matches
let observer

function play() {
  // 브라우저가 자동 재생을 막으면 첫 그림과 재생 버튼이 남는다.
  video.value.play().catch(() => {})
}
function toggle() {
  isHeld = isPlaying.value
  if (isHeld) video.value.pause()
  else play()
}

onMounted(() => {
  observer = new IntersectionObserver(
    ([entry]) => {
      if (!entry.isIntersecting) video.value.pause()
      else if (!isHeld) play()
    },
    { threshold: 0.35 },
  )
  observer.observe(video.value)
})
onBeforeUnmount(() => observer.disconnect())
</script>

<template>
  <section class="demo">
    <div class="demo__text">
      <h2 class="home-title">
        <span class="home-rise">설치하기 전에</span> <span class="home-rise">이렇게 보입니다</span>
      </h2>
      <p class="home-rise">requests를 추가해도 되는지 물어본 실제 화면입니다.</p>
      <p class="home-rise">어떤 패키지에 문제가 있는지, 팀원 환경마다 함께 설치되는지 확인하고 승인하거나 거절합니다.</p>
    </div>
    <div class="demo__screen home-rise">
      <video
        ref="video"
        :src="`/videos/${file}.mp4`"
        :poster="`/images/${file}.webp`"
        :width="width"
        :height="height"
        muted
        loop
        playsinline
        preload="none"
        aria-label="requests 추가를 요청하자 urllib3에 알려진 취약점이 있어 확인 필요로 판정되고, 승인과 거절 버튼이 나오는 화면"
        @play="isPlaying = true"
        @pause="isPlaying = false"
      />
      <button class="demo__toggle" type="button" @click="toggle">{{ isPlaying ? '멈추기' : '재생' }}</button>
    </div>
  </section>
</template>

<style scoped>
.demo {
  display: grid; gap: 40px; max-width: 1400px; margin-inline: auto;
  padding: clamp(110px, 16vw, 240px) var(--gutter) 0; font-size: clamp(17px, 1.5vw, 21px);
}
.demo__text { display: grid; align-content: center; gap: 16px; }
.demo__text .home-title { margin-bottom: 8px; font-size: clamp(36px, 4.2vw, 64px); }
.demo__text .home-title span { display: block; }
.demo__text p { max-width: 24em; color: var(--ink-2); text-wrap: pretty; }
.demo__screen { padding: clamp(12px, 2.4vw, 36px); border-radius: clamp(20px, 2.6vw, 40px); background: #d6dcf3; }
video { display: block; width: 100%; height: auto; border-radius: 12px; background: var(--ground); }
.demo__toggle {
  display: block; min-height: 44px; margin: 8px 0 -8px auto; padding: 0 8px; border: 0; background: none;
  color: var(--ink); font: 600 15px/1.2 var(--font-sans); cursor: pointer;
}
.demo__toggle:hover { text-decoration: underline; text-underline-offset: 4px; }
@media (max-width: 767px) { .demo__screen { max-width: 440px; margin-inline: auto; } }
@media (min-width: 1012px) { .demo { grid-template-columns: minmax(0, 1fr) minmax(0, 1.75fr); gap: 56px; } }
</style>
