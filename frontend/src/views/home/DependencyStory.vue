<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'

// 예시의 패키지 관계와 취약점은 PyPI와 OSV에서 확인한 값이다 (2026-12-22, requests 2.34.2, urllib3 2.5.0은 2.8.0에서 모두 수정).
const steps = [
  { title: 'AI가 requests를 써 보라고 합니다', text: ['웹에서 자료를 가져올 때', '많이 쓰는 Python 패키지입니다.'] },
  { title: '설치했더니 네 개가 같이 깔렸습니다', text: ['requests가 작동하려면 인터넷 연결과', '인증서 확인을 맡는 패키지도 필요합니다.'] },
  { title: 'urllib3에서 취약점이 발견됐습니다', text: ['2.5.0 버전에 알려진 보안 결함이 있어,', '2.8.0으로 변경해 해결했습니다.'] },
]
// 뒤에서 앞으로 겹치는 순서
const blocks = ['shadow', 'charset-normalizer', 'idna', 'certifi', 'urllib3', 'urllib3-alert', 'requests']

// 블록이 쌓이는 움직임은 CSS가 시간에 맞춰 진행하고, 스크롤에는 영향을 주지 않는다.
// 움직임이 없거나 실행되지 않으면 다 쌓인 모습이 그대로 보인다.
const story = ref(null)
const scene = ref(null)
const state = ref('')
let observer

onMounted(() => {
  state.value = 'ready'
  observer = new IntersectionObserver(
    ([entry]) => {
      if (!entry.isIntersecting) return
      state.value = 'play'
      observer.disconnect()
    },
    { threshold: 0.5 },
  )
  observer.observe(scene.value)
})
onBeforeUnmount(() => observer.disconnect())

function replay() {
  for (const animation of story.value.getAnimations({ subtree: true })) {
    animation.currentTime = 0
    animation.play()
  }
}
</script>

<template>
  <section ref="story" class="story" :class="state && `story--${state}`" aria-label="패키지 하나를 추가할 때 생기는 일">
    <div class="story__in">
      <div class="story__text">
        <ol>
          <li v-for="step in steps" :key="step.title">
            <h2>{{ step.title }}</h2>
            <p class="lines">
              <span v-for="line in step.text" :key="line">{{ line + ' ' }}</span>
            </p>
          </li>
        </ol>
        <button class="btn story__replay" type="button" @click="replay"><AppIcon name="refresh" />다시 보기</button>
      </div>
      <div ref="scene" class="story__scene">
        <img
          v-for="file in blocks"
          :key="file"
          :class="`block-${file}`"
          :src="`/images/home-block-${file}.webp`"
          width="1296"
          height="1152"
          alt=""
        />
      </div>
    </div>
  </section>
</template>

<style scoped>
.story { overflow: hidden; background: linear-gradient(#d6dcf3, #eef1ff); }
.story__in { display: grid; align-items: center; gap: 24px; max-width: 1400px; margin-inline: auto; padding: 72px var(--gutter); }
.story__text { display: grid; justify-items: start; gap: 32px; }
.story ol { display: grid; gap: 32px; }
.story h2 { margin-bottom: 8px; font-size: clamp(24px, 2.2vw, 38px); line-height: 1.3; font-weight: 800; letter-spacing: -0.035em; }
.story p { color: var(--ink-2); font-size: var(--fs-lead); }
.story__scene { position: relative; width: 100%; max-width: 660px; aspect-ratio: 9 / 8; margin-inline: auto; }
.story__scene img { position: absolute; inset: 0; width: 100%; height: 100%; }
/* 다 끝난 모습: 취약한 urllib3만 앞으로 나와 있다. */
.block-urllib3, .block-urllib3-alert { transform: translate(-1.6%, 5.4%) scale(1.025); }
@media (min-width: 1012px) {
  .story__in { grid-template-columns: minmax(0, 1fr) minmax(0, 1.1fr); padding-block: 40px; }
  /* 그림 둘레의 빈 여백만큼 당겨서 블록을 크게 보여준다. */
  .story__scene { width: 118%; max-width: none; margin: -6% -9%; }
}

.story__replay { display: none; }
@media (prefers-reduced-motion: no-preference) {
  .story__replay { display: inline-flex; }
  .story :is(img, li) { animation: 3.2s linear both paused; }
  .story--play :is(img, li) { animation-play-state: running; }
  .story li:nth-child(1) { animation-name: step-1; }
  .story li:nth-child(2) { animation-name: step-2; }
  .story li:nth-child(3) { animation-name: step-3; }
  .story .block-shadow { animation-name: shadow; }
  .story .block-requests { animation-name: requests; }
  .story .block-idna { animation-name: idna; }
  .story .block-charset-normalizer { animation-name: charset; }
  .story .block-certifi { animation-name: certifi; }
  .story .block-urllib3 { animation-name: urllib3; }
  .story .block-urllib3-alert { animation-name: alert; }
}

/* 위치는 그림 크기에 대한 %이고, 방향은 블록 그림의 원근에 맞춘 값이다. */
@keyframes step-1 { 0% { opacity: 0.3; } 8%, 100% { opacity: 1; } }
@keyframes step-2 { 0%, 28% { opacity: 0.3; } 36%, 100% { opacity: 1; } }
@keyframes step-3 { 0%, 76% { opacity: 0.3; } 84%, 100% { opacity: 1; } }
@keyframes shadow { 0%, 10% { opacity: 0; } 18%, 100% { opacity: 1; } }
/* requests가 먼저 떨어지고, 나머지가 들어올 때 들렸다가 맨 위에 놓인다. */
@keyframes requests {
  0% { transform: translateY(-120%) rotate(-7deg) scale(0.965); animation-timing-function: cubic-bezier(.5, 0, .9, .6); }
  18%, 30% { transform: translateY(25.8%) scale(0.965); animation-timing-function: ease-in-out; }
  42%, 66% { transform: translateY(-15%); animation-timing-function: ease-in; }
  74%, 100% { transform: none; }
}
@keyframes idna {
  0%, 34% { transform: translate(36%, calc(78% + 24vh)) rotate(-6deg) scale(1.3); animation-timing-function: ease-out; }
  48%, 100% { transform: none; }
}
@keyframes charset {
  0%, 38% { transform: translate(100vw, -13.7vw) rotate(5deg); animation-timing-function: ease-out; }
  52%, 100% { transform: none; }
}
@keyframes certifi {
  0%, 45% { transform: translate(100vw, -13.7vw) rotate(5deg); animation-timing-function: ease-out; }
  59%, 100% { transform: none; }
}
@keyframes urllib3 {
  0%, 51% { transform: translate(36%, calc(78% + 24vh)) rotate(-6deg) scale(1.3); animation-timing-function: ease-out; }
  65%, 84% { transform: none; animation-timing-function: ease-in-out; }
  98%, 100% { transform: translate(-1.6%, 5.4%) scale(1.025); }
}
@keyframes alert {
  0%, 78% { opacity: 0; transform: none; }
  84% { opacity: 1; transform: none; animation-timing-function: ease-in-out; }
  98%, 100% { opacity: 1; transform: translate(-1.6%, 5.4%) scale(1.025); }
}
</style>
