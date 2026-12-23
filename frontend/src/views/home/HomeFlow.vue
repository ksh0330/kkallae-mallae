<script setup>
import { ref, useTemplateRef } from 'vue'
import AppIcon from '@/components/AppIcon.vue'

// 세 단계의 화면은 실제 화면을 줄여 코드로 그린 것이다. 같은 데모 프로젝트라 버전과 개수가 서로 맞아야 한다.
// count가 0이면 OSV에서 찾지 못한 버전이다.
const FILES = [
  { name: 'requirements.txt', lines: ['djangorestframework==3.16.1', 'requests==2.32.3'] },
  { name: 'pyproject.toml', lines: ['"numpy==2.3.5",', '"pandas==2.3.3",'] },
]
const PACKAGES = [
  { name: 'djangorestframework', from: '3.16.1', to: '3.18.2', count: 5 },
  { name: 'requests', from: '2.32.3', to: '2.33.0', count: 2 },
  { name: 'numpy', from: '2.3.5', count: 0 },
  { name: 'pandas', from: '2.3.3', count: 0 },
]
const CHANGES = PACKAGES.filter((pkg) => pkg.to)
const STEPS = [
  { key: 'upload', icon: 'upload', title: '올리기', text: '의존성 파일을 올립니다.', label: 'requirements.txt와 pyproject.toml에 패키지 4개가 적혀 있는 화면' },
  { key: 'check', icon: 'search', title: '분석하기', text: '취약한 패키지를 찾습니다.', label: 'djangorestframework에서 취약점 5개, requests에서 2개를 찾고 numpy와 pandas에서는 찾지 못한 화면' },
  { key: 'fix', icon: 'refresh', title: '고치기', text: '바뀌는 줄을 보고 적용합니다.', label: 'djangorestframework는 3.18.2로, requests는 2.33.0으로 바꾸는 화면' },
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
        :id="`flow-tab-${step.key}`"
        ref="tabs"
        :key="step.key"
        type="button"
        role="tab"
        :class="{ passed: index <= current }"
        :aria-selected="current === index"
        aria-controls="flow-panel"
        :tabindex="current === index ? 0 : -1"
        @click="current = index"
      >
        <span class="flow3__dot"><AppIcon :name="step.icon" :size="20" /></span>
        <strong>{{ step.title }}</strong>
      </button>
    </div>
    <p class="flow3__text">{{ STEPS[current].text }}</p>
    <div id="flow-panel" class="flow3__panel" role="tabpanel" :aria-labelledby="`flow-tab-${STEPS[current].key}`">
      <div class="flow3__track" :style="{ transform: `translateX(-${current * 100}%)` }">
        <div v-for="(step, index) in STEPS" :key="step.key" class="flow3__slide" role="img" :aria-label="step.label" :aria-hidden="current !== index">
          <div class="mock">
            <template v-if="step.key === 'upload'">
              <p class="mock__title">의존성 파일</p>
              <div v-for="file in FILES" :key="file.name" class="mock__file">
                <p class="mock__name"><AppIcon name="file" :size="16" />{{ file.name }}</p>
                <p v-for="line in file.lines" :key="line" class="mock__line"><code>{{ line }}</code></p>
              </div>
            </template>
            <template v-else-if="step.key === 'check'">
              <p class="mock__title">패키지별 결과</p>
              <div v-for="pkg in PACKAGES" :key="pkg.name" class="mock__row">
                <p>
                  <strong>{{ pkg.name }}</strong><span>{{ pkg.from }}</span>
                  <span v-if="pkg.count" class="tag v-block"><AppIcon name="alert" />취약점 {{ pkg.count }}개</span>
                  <span v-else class="tag v-pass"><AppIcon name="check" />알려진 취약점 미발견</span>
                </p>
              </div>
            </template>
            <template v-else>
              <div v-for="pkg in CHANGES" :key="pkg.name" class="mock__diff">
                <p class="del"><code>- {{ pkg.name }}=={{ pkg.from }}</code></p>
                <p class="add"><code>+ {{ pkg.name }}=={{ pkg.to }}</code></p>
              </div>
            </template>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.flow3 { display: grid; grid-template-columns: minmax(0, 1fr); gap: 16px; width: min(100%, 760px); margin-inline: auto; }
.flow3__tabs { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); }
button { position: relative; display: grid; justify-items: center; gap: 8px; padding: 0; border: 0; background: none; color: var(--ink-2); font: inherit; cursor: pointer; }
/* 점과 점을 잇는 선. 지나온 곳까지 채운다. */
button + button::before { content: ''; position: absolute; top: 21px; right: calc(50% + 30px); width: calc(100% - 60px); height: 3px; border-radius: 2px; background: var(--line); transition: background-color 0.3s; }
button.passed::before { background: var(--brand); }
.flow3__dot { display: grid; place-items: center; width: 44px; height: 44px; border: 2px solid var(--line); border-radius: 50%; background: var(--ground); transition: background-color 0.3s, border-color 0.3s, box-shadow 0.3s; }
button.passed .flow3__dot { border-color: var(--brand); color: var(--brand); }
button[aria-selected='true'] { color: var(--ink); }
button[aria-selected='true'] .flow3__dot { background: var(--brand); color: var(--on-brand); box-shadow: 0 0 0 5px var(--brand-tint); }
button:hover .flow3__dot { border-color: var(--brand); }
button strong { font-size: var(--fs-lead); }
.flow3__text { margin: 0; color: var(--ink-2); text-align: center; }
.flow3__panel { overflow: hidden; border-radius: 16px; background: var(--brand-tint); }
/* 세 화면을 옆으로 나란히 두고 밀어서 바꾼다. 높이는 가장 긴 화면에 맞는다. */
.flow3__track { display: flex; transition: transform 0.45s cubic-bezier(0.22, 1, 0.36, 1); }
.flow3__slide { display: grid; flex: 0 0 100%; min-width: 0; align-items: center; padding: clamp(12px, 4vw, 40px); }
.mock {
  display: grid; grid-template-columns: minmax(0, 1fr); gap: 10px; width: min(100%, 540px); margin-inline: auto; padding: clamp(14px, 3vw, 24px);
  border-radius: var(--radius-card); background: var(--ground); box-shadow: 0 16px 40px rgb(20 26 60 / 0.14); font-size: clamp(13px, 3.6vw, 16px);
}
.mock p { margin: 0; }
.mock code { overflow-wrap: anywhere; }
.mock__title { font-size: 1.15em; font-weight: 800; }
.mock__file { overflow: hidden; border: 1px solid var(--line); border-radius: var(--radius); }
.mock__name { display: flex; align-items: center; gap: 6px; padding: 8px 12px; border-bottom: 1px solid var(--line); background: var(--brand-tint); font-weight: 700; }
.mock__line { padding: 4px 12px; }
.mock__row { padding-top: 10px; border-top: 1px solid var(--line); }
.mock__row p:first-child { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 10px; }
.mock__row strong { overflow-wrap: anywhere; }
.mock__row .tag { font-size: 0.9em; }
.mock__diff { overflow: hidden; border: 1px solid var(--line); border-radius: var(--radius); }
.mock__diff p { padding: 6px 12px; }
.del { background: var(--block-bg); }
.add { background: var(--pass-bg); font-weight: 700; }
@media (prefers-reduced-motion: reduce) { .flow3__track, .flow3__dot, button::before { transition: none; } }
</style>
