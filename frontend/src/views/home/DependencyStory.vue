<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { vReveal } from '@/composables/reveal'
import BlockScene from './BlockScene.vue'

// 예시의 패키지 관계와 취약점은 PyPI와 OSV에서 확인한 값이다 (2026-12-22, requests 2.34.2, urllib3 2.5.0은 2.8.0에서 모두 수정).
const steps = [
  { title: 'AI가 requests를 써 보라고 합니다', text: ['웹에서 자료를 가져올 때', '많이 쓰는 Python 패키지입니다.'] },
  { title: '설치했더니 네 개가 같이 깔렸습니다', text: ['requests가 작동하려면 인터넷 연결과', '인증서 확인을 맡는 패키지도 필요합니다.'] },
  { title: 'urllib3에서 취약점이 발견됐습니다', text: ['2.5.0 버전에 알려진 보안 결함이 있어,', '2.8.0으로 변경해 해결했습니다.'] },
]

// 글은 평소처럼 스크롤되고 그림만 옆에 붙어 있다. 스크롤 양에 묶지 않고, 글이 화면 가운데를 지날 때 단계만 바꾼다.
const items = ref([])
const stage = ref(1)
const passed = new Set()
let observer

onMounted(() => {
  // 위쪽을 넉넉히 넓혀, 지나간 글은 계속 지난 것으로 센다. 빠르게 지나가도 마지막 단계가 맞는다.
  observer = new IntersectionObserver(
    (entries) => {
      for (const { target, isIntersecting } of entries) passed[isIntersecting ? 'add' : 'delete'](target)
      stage.value = Math.max(1, passed.size)
    },
    { rootMargin: '100000px 0px -50% 0px' },
  )
  items.value.forEach((item) => observer.observe(item))
})
onBeforeUnmount(() => observer.disconnect())
</script>

<template>
  <section class="story" aria-label="패키지 하나를 추가할 때 생기는 일">
    <div class="story__in">
      <ol>
        <li v-for="(step, index) in steps" :key="step.title" ref="items" :class="{ current: stage === index + 1 }">
          <div class="story__text">
            <h2>{{ step.title }}</h2>
            <p class="lines">
              <span v-for="line in step.text" :key="line">{{ line + ' ' }}</span>
            </p>
          </div>
          <BlockScene v-reveal class="story__each" :stage="index + 1" />
        </li>
      </ol>
      <div class="story__side"><BlockScene class="story__scene" :stage="stage" /></div>
    </div>
  </section>
</template>

<style scoped>
.story { background: linear-gradient(#d6dcf3, #eef1ff); overflow: clip; }
.story__in { max-width: var(--frame); margin-inline: auto; padding: 56px var(--gutter); }
.story ol { display: grid; gap: 40px; }
.story h2 { margin-bottom: 8px; font-size: clamp(24px, 2.2vw, 38px); line-height: 1.3; font-weight: 800; letter-spacing: -0.035em; }
.story p { color: var(--ink-2); font-size: var(--fs-lead); }
.story__side { display: none; }

@media (min-width: 1012px) {
  .story__in { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.1fr); gap: 24px; padding-block: 0; }
  .story ol { gap: 0; }
  .story li { display: flex; align-items: center; min-height: 60svh; }
  .story__text { opacity: 0.5; transition: opacity 0.35s; }
  .current .story__text { opacity: 1; }
  .story__each { display: none; }
  .story__side { position: sticky; top: var(--topbar); display: grid; place-items: center; height: calc(100svh - var(--topbar)); }
  /* 그림 둘레의 빈 여백만큼 넓혀서 블록을 크게 보여준다. */
  .story__scene { width: min(118%, 125svh - 95px); margin-inline: -9%; }
}
@media (prefers-reduced-motion: reduce) { .story__text { transition: none; } }
</style>
