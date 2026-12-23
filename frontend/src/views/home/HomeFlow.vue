<script setup>
import { ref, useTemplateRef } from 'vue'

// 세 단계의 화면은 같은 데모 프로젝트를 차례로 찍은 것이다. 버전과 개수가 서로 맞아야 한다.
const STEPS = [
  { title: '올리기', text: '의존성 파일을 올립니다.', image: 'upload', width: 544, height: 214, alt: 'requirements.txt에 djangorestframework 3.16.1과 requests 2.32.3이 적혀 있는 의존성 파일 화면' },
  { title: '분석하기', text: '취약한 패키지를 찾습니다.', image: 'check', width: 544, height: 314, alt: '두 패키지에 취약점 발견 표시가 붙은 분석 결과 화면' },
  { title: '고치기', text: '바뀌는 줄을 보고 적용합니다.', image: 'fix', width: 520, height: 398, alt: '두 패키지의 버전을 3.18.2와 2.33.0으로 바꾸는 확인 화면' },
]
const current = ref(0)
const tabs = useTemplateRef('tabs')

// 화살표 키로도 단계를 옮긴다.
function move(offset) {
  current.value = (current.value + offset + STEPS.length) % STEPS.length
  tabs.value[current.value].focus()
}
</script>

<template>
  <div class="flow3">
    <div class="flow3__tabs" role="tablist" aria-label="사용 단계" aria-orientation="vertical" @keydown.left.prevent="move(-1)" @keydown.right.prevent="move(1)" @keydown.up.prevent="move(-1)" @keydown.down.prevent="move(1)">
      <button
        v-for="(step, index) in STEPS"
        :id="`flow-tab-${index}`"
        ref="tabs"
        :key="step.image"
        type="button"
        role="tab"
        :aria-selected="current === index"
        aria-controls="flow-panel"
        :tabindex="current === index ? 0 : -1"
        @click="current = index"
      >
        <strong>{{ step.title }}</strong>
        <span class="flow3__text">{{ step.text }}</span>
      </button>
    </div>
    <div id="flow-panel" class="flow3__panel" role="tabpanel" :aria-labelledby="`flow-tab-${current}`">
      <!-- 세 그림을 같은 칸에 겹쳐 두어 바꿔도 높이가 흔들리지 않는다. -->
      <img
        v-for="(step, index) in STEPS"
        :key="step.image"
        :class="{ shown: current === index }"
        :src="`/images/home-step-${step.image}.webp`"
        :width="step.width"
        :height="step.height"
        :alt="step.alt"
        :aria-hidden="current !== index"
      />
    </div>
  </div>
</template>

<style scoped>
/* 왼쪽은 단계 이름을 세로로, 오른쪽은 그 단계의 화면. 상자 없이 얇은 선으로 지금 단계를 표시한다. */
.flow3 { display: grid; gap: 24px; width: 100%; max-width: var(--frame); margin-inline: auto; }
.flow3__tabs { display: grid; align-content: center; border-left: 2px solid var(--line); }
button {
  display: grid; justify-items: start; gap: 6px; margin-left: -2px; padding: 12px 0 12px 20px; border: 0; border-left: 2px solid transparent;
  background: none; color: var(--ink-2); font: inherit; text-align: left; cursor: pointer;
}
button:hover strong { color: var(--brand); }
button[aria-selected='true'] { border-left-color: var(--brand); color: var(--ink); }
strong { font-size: var(--fs-lead); font-weight: 700; transition: font-size 0.25s; }
[aria-selected='true'] strong { font-size: clamp(22px, 2.4vw, 32px); font-weight: 800; letter-spacing: -0.03em; }
.flow3__text { display: none; color: var(--ink-2); }
[aria-selected='true'] .flow3__text { display: block; }
.flow3__panel { display: grid; padding: clamp(12px, 4vw, 48px); border-radius: 16px; background: var(--brand-tint); }
img {
  grid-area: 1 / 1; place-self: center; width: 100%; max-width: 640px; height: auto; border-radius: var(--radius-card);
  background: var(--ground); box-shadow: 0 16px 40px rgb(20 26 60 / 0.16); opacity: 0; transform: translateY(16px);
  transition: opacity 0.4s, transform 0.5s cubic-bezier(0.22, 1, 0.36, 1);
}
img.shown { opacity: 1; transform: none; }
/* 휴대폰에서는 화면 속 글자가 읽히게 크게 두고 옆으로 밀어 본다. */
@media (max-width: 599px) {
  .flow3__panel { overflow: auto hidden; padding: 12px; }
  img { width: 480px; max-width: none; justify-self: start; }
}
@media (min-width: 900px) {
  .flow3 { grid-template-columns: minmax(0, 260px) minmax(0, 1fr); gap: 48px; }
}
@media (prefers-reduced-motion: reduce) { strong, img { transition: none; } }
</style>
