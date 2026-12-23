<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'

// 실제 서비스에서 urllib3 2.5.0을 추가 요청하는 과정을 녹화한 화면이다 (2026-12-22, 판정을 기다리는 시간만 줄임).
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
        <span class="home-rise">깔아도 되는지</span> <span class="home-rise">바로 확인하세요</span>
      </h2>
      <p class="lines home-rise">
        <span>추가하려는 패키지를 적으면 취약점이 있는지, </span>
        <span>팀이 쓰는 환경에서 같이 설치되는지 알려 줍니다. </span>
      </p>
      <p class="home-rise">결과를 보고 승인할지 거절할지는 팀에서 정하면 됩니다.</p>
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
        aria-label="urllib3 2.5.0 추가를 요청하자 알려진 취약점이 있어 확인 필요로 판정되고, 승인과 거절 버튼이 나오는 화면"
        @play="isPlaying = true"
        @pause="isPlaying = false"
      />
      <button class="demo__toggle" type="button" :aria-label="isPlaying ? '영상 멈추기' : '영상 재생'" @click="toggle">
        <AppIcon :name="isPlaying ? 'pause' : 'play'" :size="24" />
      </button>
    </div>
  </section>
</template>

<style scoped>
.demo {
  display: grid; gap: 40px; max-width: 1400px; margin-inline: auto;
  padding: clamp(110px, 12vw, 180px) var(--gutter) 0; font-size: max(17px, var(--fs-lead) - 2px);
}
.demo__text { display: grid; align-content: center; gap: 16px; }
.demo__text .home-title { margin-bottom: 8px; font-size: clamp(36px, 3vw, 44px); }
.demo__text .home-title span { display: block; }
.demo__text p { color: var(--ink-2); }
.demo__screen { padding: clamp(12px, 2.4vw, 36px); border-radius: clamp(20px, 2.6vw, 40px); background: #d6dcf3; }
video { display: block; width: 100%; height: auto; border-radius: 12px; background: var(--ground); }
.demo__toggle {
  display: grid; place-items: center; width: 44px; height: 44px; margin: 8px 0 -8px auto; padding: 0;
  border: 0; border-radius: 50%; background: none; color: var(--ink); cursor: pointer;
}
.demo__toggle:hover { background: rgb(255 255 255 / 0.6); }
@media (max-width: 767px) { .demo__screen { max-width: 440px; margin-inline: auto; } }
@media (min-width: 1280px) { .demo { grid-template-columns: minmax(0, 1fr) minmax(0, 1.75fr); gap: 56px; } }
</style>
