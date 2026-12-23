<script setup>
import { onBeforeUnmount, onMounted, ref, useTemplateRef } from 'vue'
import BlockScene from './BlockScene.vue'

// 예시의 패키지 관계와 취약점은 PyPI와 OSV에서 확인한 값이다 (2026-12-22, requests 2.34.2, urllib3 2.5.0은 2.8.0에서 모두 수정).
const steps = [
  { title: 'AI가 requests를 써 보라고 합니다', text: ['웹에서 자료를 가져올 때', '많이 쓰는 Python 패키지입니다.'] },
  { title: '설치했더니 네 개가 같이 깔렸습니다', text: ['requests가 작동하려면 인터넷 연결과', '인증서 확인을 맡는 패키지도 필요합니다.'] },
  { title: 'urllib3에서 취약점이 발견됐습니다', text: ['2.5.0 버전에 알려진 보안 결함이 있어,', '2.8.0으로 변경해 해결했습니다.'] },
]

// 화면은 붙어 있고 글 자리도 그대로다. 스크롤은 평소처럼 흘러가며, 지나온 만큼 블록만 쌓인다.
// 한 번 나타난 단계는 위로 올려도 그대로 둔다.
const section = useTemplateRef('section')
const stage = ref(0)

function measure() {
  const { top, height } = section.value.getBoundingClientRect()
  const view = window.innerHeight
  if (top > view * 0.6) return
  const passed = Math.max(0, -top) / Math.max(1, height - view)
  stage.value = Math.max(stage.value, passed < 0.3 ? 1 : passed < 0.65 ? 2 : 3)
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
          <li v-for="(step, index) in steps" :key="step.title" :class="{ done: stage > index, current: stage === index + 1 }">
            <span class="story__no" aria-hidden="true">{{ index + 1 }}</span>
            <div>
              <h2>{{ step.title }}</h2>
              <p class="lines">
                <span v-for="line in step.text" :key="line">{{ line + ' ' }}</span>
              </p>
            </div>
          </li>
        </ol>
        <BlockScene class="story__scene" :stage="stage" />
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
.story__scene { grid-row: 1; justify-self: center; width: min(100%, 46svh); }
/* 휴대폰: 세 글을 같은 자리에 겹쳐 두고 지금 단계만 보인다. */
.story__list { display: grid; }
.story__list li { grid-area: 1 / 1; display: flex; gap: 14px; opacity: 0; transition: opacity 0.4s; }
.story__list li.current { opacity: 1; }
.story__no { display: none; }
.story h2 { margin-bottom: 8px; font-size: clamp(22px, 2.4vw, 36px); line-height: 1.3; font-weight: 800; letter-spacing: -0.035em; }
.story p { color: #c9d0f0; font-size: var(--fs-lead); }

/* 넓은 화면: 글은 왼쪽 같은 자리에 모두 두고, 지금 단계만 밝게 한다. */
@media (min-width: 900px) {
  .story__in { grid-template-columns: minmax(0, 1fr) minmax(0, 1.1fr); align-items: center; gap: 32px; }
  .story__list { gap: clamp(20px, 4svh, 40px); }
  .story__list li { grid-area: auto; opacity: 0.18; }
  .story__list li.done { opacity: 0.55; }
  .story__list li.current { opacity: 1; }
  .story__no { display: grid; flex: none; place-items: center; width: 36px; height: 36px; border: 1px solid rgb(255 255 255 / 0.4); border-radius: 50%; font-weight: 800; }
  .current .story__no { border-color: #fff; background: #fff; color: var(--brand); }
  .story__scene { grid-row: auto; width: min(112%, 100svh); margin-inline: -6%; }
}
/* 화면이 아주 낮으면 붙이지 않고 모두 보여 준다. */
@media (max-height: 520px) {
  .story { height: auto; }
  .story__stage { position: static; height: auto; padding-block: 24px; }
  .story__list { gap: 20px; }
  .story__list li { grid-area: auto; opacity: 1; }
}
@media (prefers-reduced-motion: reduce) { .story__list li { transition: none; } }
</style>
