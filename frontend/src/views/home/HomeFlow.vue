<script setup>
import { ref, useTemplateRef } from 'vue'

// 세 단계의 화면은 같은 데모 프로젝트를 차례로 찍은 것이다. 버전과 개수가 서로 맞아야 한다.
const STEPS = [
  { title: '올리기', text: '의존성 파일을 올립니다.', image: 'upload', width: 544, height: 214, alt: 'requirements.txt에 djangorestframework 3.16.1과 requests 2.32.3이 적혀 있는 의존성 파일 화면' },
  { title: '점검하기', text: '취약한 패키지를 찾습니다.', image: 'check', width: 544, height: 314, alt: '두 패키지에 취약점 발견 표시가 붙은 분석 결과 화면' },
  { title: '고치기', text: '바뀌는 줄을 보고 적용합니다.', image: 'fix', width: 520, height: 398, alt: '두 패키지의 버전을 3.18.2와 2.33.0으로 바꾸는 확인 화면' },
]
const current = ref(0)
const tabs = useTemplateRef('tabs')

// 좌우 화살표로도 단계를 옮긴다.
function move(offset) {
  current.value = (current.value + offset + STEPS.length) % STEPS.length
  tabs.value[current.value].focus()
}
</script>

<template>
  <div class="flow3">
    <div class="flow3__tabs" role="tablist" aria-label="사용 단계" @keydown.left.prevent="move(-1)" @keydown.right.prevent="move(1)">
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
        <span class="flow3__no">{{ index + 1 }}</span>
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
.flow3 { display: grid; gap: 16px; width: min(100%, 880px); margin-inline: auto; }
.flow3__tabs { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: clamp(6px, 1.5vw, 16px); }
button {
  display: grid; justify-items: center; align-content: start; gap: 6px; padding: 16px 6px; border: 1px solid var(--line);
  border-radius: var(--radius-card); background: var(--ground); color: var(--ink); font: inherit; cursor: pointer;
  transition: transform 0.25s, box-shadow 0.25s, border-color 0.25s;
}
button:hover { transform: translateY(-4px); box-shadow: 0 10px 24px rgb(70 83 155 / 0.18); }
button[aria-selected='true'] { border-color: var(--brand); background: var(--brand-tint); box-shadow: inset 0 -4px 0 var(--brand); }
.flow3__no { display: grid; place-items: center; width: 32px; height: 32px; border-radius: 50%; background: var(--brand-tint); color: var(--brand); font-weight: 800; }
[aria-selected='true'] .flow3__no { background: var(--brand); color: var(--on-brand); }
strong { font-size: var(--fs-lead); }
.flow3__text { color: var(--ink-2); font-size: var(--fs-small); text-wrap: balance; }
.flow3__panel { display: grid; padding: clamp(12px, 4vw, 40px); border-radius: 16px; background: var(--brand-tint); }
img {
  grid-area: 1 / 1; place-self: center; width: auto; max-width: 100%; height: auto; border-radius: var(--radius-card);
  background: var(--ground); box-shadow: 0 16px 40px rgb(20 26 60 / 0.16); opacity: 0; transform: translateY(16px);
  transition: opacity 0.4s, transform 0.5s cubic-bezier(0.22, 1, 0.36, 1);
}
img.shown { opacity: 1; transform: none; }
@media (prefers-reduced-motion: reduce) {
  button, img { transition: none; }
  button:hover { transform: none; }
}
</style>
