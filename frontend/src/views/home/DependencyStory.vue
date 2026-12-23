<script setup>
import { onBeforeUnmount, onMounted, ref, useTemplateRef } from 'vue'
import BlockScene from './BlockScene.vue'

// 예시의 패키지 관계와 취약점은 PyPI와 OSV에서 확인한 값이다 (2026-12-22, requests 2.34.2, urllib3 2.5.0은 2.8.0에서 모두 수정).
// title은 [앞, 강조할 말, 뒤]
const steps = [
  { title: ['AI가 ', 'requests', '를 추천했습니다'], text: ['웹에서 자료를 가져올 때', '많이 쓰는 Python 패키지입니다.'] },
  { title: ['설치했더니 ', '네 개', '가 함께 설치됐습니다'], text: ['requests가 작동하려면 인터넷 연결과', '인증서 확인을 맡는 패키지도 필요합니다.'] },
  { title: ['urllib3에서 ', '취약점', '이 발견됐습니다'], text: ['2.5.0 버전에 알려진 보안 결함이 있습니다.', '2.8.0으로 바꾸면 해결됩니다.'] },
]

// 화면은 붙어 있고 글 자리도 그대로다. 스크롤은 평소처럼 흘러가며, 지나온 만큼 블록이 쌓인다.
// 위로 올리면 온 순서를 거꾸로 되돌아간다.
const section = useTemplateRef('section')
const stage = ref(0)

function measure() {
  const { top, height } = section.value.getBoundingClientRect()
  const view = window.innerHeight
  if (top > view * 0.6) {
    stage.value = 0
    return
  }
  const passed = Math.max(0, -top) / Math.max(1, height - view)
  stage.value = passed < 0.25 ? 1 : passed < 0.5 ? 2 : passed < 0.75 ? 3 : 4
}
onMounted(() => {
  window.addEventListener('scroll', measure, { passive: true })
  window.addEventListener('resize', measure)
  measure()
})
onBeforeUnmount(() => {
  window.removeEventListener('scroll', measure)
  window.removeEventListener('resize', measure)
})
</script>

<template>
  <section ref="section" class="story" aria-label="패키지 하나를 추가할 때 생기는 일">
    <div class="story__stage">
      <div class="story__in">
        <ol class="story__list">
          <li v-for="(step, index) in steps" :key="step.title[1]" :class="{ done: stage > index + 1, current: Math.min(stage, 3) === index + 1 }">
            <div>
              <h2>{{ step.title[0] }}<em>{{ step.title[1] }}</em>{{ step.title[2] }}</h2>
              <p class="lines">
                <span v-for="line in step.text" :key="line">{{ line + ' ' }}</span>
              </p>
            </div>
          </li>
        </ol>
        <!-- 마지막에는 해결된 모습(2)으로 돌아와 urllib3가 제자리와 원래 색이 된다. -->
        <BlockScene class="story__scene" :stage="stage === 4 ? 2 : stage" />
      </div>
    </div>
  </section>
</template>

<style scoped>
/* 높이가 클수록 천천히 쌓인다. */
.story { height: 260svh; background: #141a3c; color: #fff; }
.story__stage {
  position: sticky; top: var(--home-head); display: grid; place-items: center; overflow: hidden;
  height: calc(100svh - var(--home-head));
  background: radial-gradient(60% 55% at 68% 52%, rgb(108 124 214 / 0.45), transparent 70%);
}
.story__in { display: grid; align-content: center; gap: 8px; width: 100%; max-width: var(--frame); padding: 16px var(--gutter); }
.story__scene { grid-row: 1; justify-self: center; width: min(112%, 46svh); margin-inline: -6%; }
/* 좁은 화면도 넓은 화면처럼 세 글을 모두 두고 지금 단계만 밝게 한다. */
.story__list { display: grid; gap: 14px; }
/* 지금 단계는 흰 글씨와 밝은 강조색, 나머지는 읽을 수 있을 만큼만 어둡게 둔다. */
.story__list li { opacity: 0.45; transition: opacity 0.4s; }
.story__list li.current { opacity: 1; }
.story em { font-style: normal; }
.story li.current em { color: #ffc46b; }
.story li.current p { color: #fff; }
.story h2 { margin-bottom: 4px; font-size: clamp(19px, 2.4vw, 36px); line-height: 1.3; font-weight: 800; letter-spacing: -0.035em; }
.story p { color: #c9d0f0; font-size: var(--fs-small); }

/* 넓은 화면: 글은 왼쪽 같은 자리에 모두 두고, 지금 단계만 밝게 한다. */
@media (min-width: 900px) {
  .story__in { grid-template-columns: minmax(0, 1fr) minmax(0, 1.1fr); align-items: center; gap: 32px; }
  .story__list { gap: clamp(20px, 4svh, 40px); }
  .story p { font-size: var(--fs-lead); }
  .story__scene { grid-row: auto; width: min(106%, 100svh); margin-inline: 0 -6%; }
}
/* 화면이 아주 낮으면 붙이지 않고 모두 보여 준다. */
@media (max-height: 520px) {
  .story { height: auto; }
  .story__stage { position: static; height: auto; padding-block: 24px; }
  .story__list li { opacity: 1; }
}
@media (prefers-reduced-motion: reduce) { .story__list li { transition: none; } }
</style>
