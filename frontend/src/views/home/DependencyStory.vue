<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'

// 예시의 패키지 관계와 취약점은 PyPI와 OSV에서 확인한 값이다 (2026-12-22, python-jose 3.5.0, ecdsa 0.19.2).
const steps = [
  { title: 'AI가 python-jose를\n추천했습니다', text: '로그인 기능에 쓰는 패키지입니다.' },
  { title: '깔면 네 개가\n더 따라옵니다', text: 'ecdsa, six, rsa, pyasn1도 함께 설치됩니다.' },
  { title: '그중 하나에\n취약점이 있습니다', text: 'ecdsa에는 고쳐진 버전이 없는 취약점이 남아 있습니다.' },
]

const active = ref(0)
const markers = ref([])
let observer

// 화면 가운데를 지나는 구간의 순서로 장면을 바꾼다.
onMounted(() => {
  observer = new IntersectionObserver(
    (entries) => {
      const entry = entries.find(({ isIntersecting }) => isIntersecting)
      if (entry) active.value = markers.value.indexOf(entry.target)
    },
    { rootMargin: '-50% 0px -50% 0px' },
  )
  markers.value.forEach((marker) => observer.observe(marker))
})
onBeforeUnmount(() => observer?.disconnect())
</script>

<template>
  <section class="story" aria-label="패키지 하나를 추가할 때 생기는 일">
    <div class="story__stage">
      <picture v-for="(step, index) in steps" :key="step.title">
        <source
          media="(min-aspect-ratio: 8/5)"
          :srcset="`/images/home-stack-${index + 1}.webp`"
        />
        <img
          class="story__img"
          :class="{ 'is-on': index <= active }"
          :src="`/images/home-stack-${index + 1}-mobile.webp`"
          alt=""
          loading="lazy"
        />
      </picture>
      <ol>
        <li v-for="(step, index) in steps" :key="step.title" class="story__step" :class="{ 'is-on': index === active }">
          <h2 class="home-title">{{ step.title }}</h2>
          <p>{{ step.text }}</p>
        </li>
      </ol>
    </div>
    <div class="story__track" aria-hidden="true">
      <div v-for="step in steps" :key="step.title" ref="markers"></div>
    </div>
  </section>
</template>

<style scoped>
.story { position: relative; height: 340svh; background: #d6dcf3; }
.story__stage { position: sticky; top: 0; height: 100svh; overflow: hidden; background: linear-gradient(#d6dcf3 45%, #ecf0ff); }
.story__track { position: absolute; inset: 0; display: grid; grid-auto-rows: 1fr; pointer-events: none; }

/* 기본: 글은 위, 그림은 아래 */
.story__img {
  position: absolute; bottom: 0; left: 50%; height: min(62%, 88vw); aspect-ratio: 9 / 8; opacity: 0;
  transform: translateX(-50%);
  /* 그림 가장자리를 바탕색에 자연스럽게 잇는다 */
  mask: linear-gradient(90deg, transparent, #000 10% 90%, transparent), linear-gradient(transparent, #000 12% 88%, transparent);
  mask-composite: intersect;
}
.story__step {
  position: absolute; inset: 0; display: grid; align-content: start; gap: 20px;
  padding: 11svh clamp(24px, 6vw, 110px) 0; opacity: 0; font-size: clamp(18px, 1.7vw, 24px);
}
.story__step p { max-width: 22em; }
.story__step .home-title { white-space: pre-line; }
.is-on { opacity: 1; }

/* 옆으로 넓은 화면: 글은 왼쪽, 그림은 화면 전체. 위 picture의 조건과 같게 유지한다 */
@media (min-aspect-ratio: 8/5) {
  .story__img {
    left: 0; width: 100%; height: 100%; aspect-ratio: auto; transform: none; mask: none;
    object-fit: cover; object-position: 100% 50%;
  }
  .story__step { align-content: center; padding-top: 0; }
  .story__step .home-title { font-size: min(4vw, 76px); }
  .story__step p { max-width: 15em; }
}
@media (prefers-reduced-motion: no-preference) {
  .story__img { transition: opacity 0.5s; }
  .story__step { transition: opacity 0.35s; }
}
</style>
