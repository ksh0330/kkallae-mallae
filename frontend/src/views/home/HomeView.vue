<script setup>
import { onBeforeUnmount, onMounted, ref, useTemplateRef } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import StepFlow from '@/components/StepFlow.vue'
import { vReveal } from '@/composables/reveal'
import DependencyStory from './DependencyStory.vue'
import HomeSection from './HomeSection.vue'
import ResultPreview from './ResultPreview.vue'

const HOW_STEPS = [
  { icon: 'search', title: '고르기', text: ['쓸 패키지를 찾고', '정보와 취약점을 봅니다.'] },
  { icon: 'plus', title: '추가하기', text: ['팀 환경에 맞는지', '판정을 보고 승인합니다.'] },
  { icon: 'eye', title: '점검하기', text: ['의존성 파일을 올려', '알려진 취약점을 찾습니다.'] },
  { icon: 'refresh', title: '고치기', text: ['바꿀 버전 후보를 비교해', '파일에 적용합니다.'] },
  { icon: 'users', title: '공유하기', text: ['정한 버전을 파일로', '팀과 AI 도구에 전합니다.'] },
]

// 기능마다 한 줄씩만 적는다.
const FEATURES = [
  { icon: 'search', title: '패키지 검색', text: '이름이나 용도로 찾고 취약점 기록을 봅니다.' },
  { icon: 'upload', title: '의존성 파일 분석', text: 'requirements.txt, pyproject.toml, uv.lock 등을 읽습니다.' },
  { icon: 'refresh', title: '버전 변경안', text: '함께 설치되는 버전 후보를 계산합니다.' },
  { icon: 'spark', title: 'AI 추천과 설명', text: '패키지를 추천하고 결과를 쉽게 풀어 줍니다.' },
  { icon: 'users', title: '팀 승인', text: '새 패키지는 판정을 보고 함께 정합니다.' },
  { icon: 'file', title: '버전 파일 내보내기', text: 'constraints.txt와 AGENTS.md를 만듭니다.' },
  { icon: 'check', title: '.gitignore 만들기', text: '올리면 안 되는 파일 목록을 만듭니다.' },
  { icon: 'comment', title: '커뮤니티', text: '설치하고 대응한 경험을 나눕니다.' },
]
const WAYS = [
  { icon: 'user', title: '혼자 쓸 때', steps: ['프로젝트를 만들고 파일을 올립니다.', '취약한 패키지를 확인합니다.', '바꿀 버전을 골라 적용합니다.'] },
  { icon: 'users', title: '팀과 함께 쓸 때', steps: ['사용자명이나 이메일로 팀원을 초대합니다.', '새 패키지는 요청하고 승인합니다.', '정한 버전을 파일로 나눠 씁니다.'] },
]

// 첫 화면 아래에 붙는 구역 메뉴. 보고 있는 구역에 밑줄을 긋는다.
const SECTIONS = [
  { id: 'story', label: '예시' },
  { id: 'how', label: '사용 방법' },
  { id: 'features', label: '기능' },
  { id: 'team', label: '혼자 또는 팀' },
  { id: 'result', label: '분석 결과' },
]
const current = ref('')
const root = useTemplateRef('root')
let observer

onMounted(() => {
  observer = new IntersectionObserver(
    (entries) => {
      for (const { target, isIntersecting } of entries) {
        if (isIntersecting) current.value = target.id
        else if (current.value === target.id && target.id === SECTIONS[0].id) current.value = ''
      }
    },
    { rootMargin: '-45% 0px -54% 0px' },
  )
  SECTIONS.forEach(({ id }) => observer.observe(root.value.querySelector(`#${id}`)))
})
onBeforeUnmount(() => observer.disconnect())

const go = (id) => root.value.querySelector(`#${id}`).scrollIntoView({
  behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth',
})
</script>

<template>
  <div ref="root" class="home">
    <section class="hero">
      <picture>
        <source media="(min-aspect-ratio: 1/1)" srcset="/images/home-hero.webp" />
        <img class="hero__img" src="/images/home-hero-mobile.webp" alt="" fetchpriority="high" />
      </picture>
      <div class="hero__text">
        <h1>깔까 말까<br />고민될 때</h1>
        <p class="hero__topic">AI 기반 오픈소스 의존성 분석 및<br class="wide" /> 보안 취약점 대응 플랫폼</p>
        <p class="hero__lead">Python 패키지를 넣기 전에 확인하고,<br />넣은 뒤에는 취약점을 찾아 고칩니다.</p>
      </div>
    </section>

    <nav class="subnav" aria-label="홈 안에서 이동">
      <a v-for="section in SECTIONS" :key="section.id" class="subnav__link" :href="`#${section.id}`" :aria-current="current === section.id ? 'true' : undefined" @click.prevent="go(section.id)">{{ section.label }}</a>
    </nav>

    <div id="story" class="anchor"><DependencyStory /></div>

    <div id="how" class="anchor">
      <HomeSection title="고르기부터 공유까지" lead="패키지를 고르는 순간부터 팀에 나누는 일까지 한곳에서 합니다.">
        <StepFlow v-reveal="120" :steps="HOW_STEPS" cards />
      </HomeSection>
    </div>

    <div id="features" class="anchor">
      <HomeSection title="할 수 있는 일" lead="판정은 AI가 아니라 PyPI와 OSV의 데이터로 합니다." tint>
        <ul class="features">
          <li v-for="(feature, index) in FEATURES" :key="feature.title" v-reveal="(index % 4) * 100">
            <span class="features__icon"><AppIcon :name="feature.icon" :size="26" /></span>
            <h3>{{ feature.title }}</h3>
            <p>{{ feature.text }}</p>
          </li>
        </ul>
      </HomeSection>
    </div>

    <div id="team" class="anchor">
      <HomeSection title="혼자서도, 팀과 함께도" lead="팀원을 초대하지 않아도 모든 분석을 쓸 수 있습니다.">
        <div class="ways">
          <article v-for="(way, index) in WAYS" :key="way.title" v-reveal="index * 150">
            <span class="features__icon"><AppIcon :name="way.icon" :size="30" /></span>
            <h3>{{ way.title }}</h3>
            <ol>
              <li v-for="step in way.steps" :key="step">{{ step }}</li>
            </ol>
          </article>
        </div>
      </HomeSection>
    </div>

    <div id="result" class="anchor">
      <HomeSection title="무엇을 바꿔야 하는지 보입니다" lead="취약점이 있는 패키지와 바꿀 버전 후보를 나란히 보여 줍니다." tint>
        <ResultPreview />
      </HomeSection>
    </div>
  </div>
</template>

<style scoped>
.home { --subnav: 48px; --home-head: var(--subnav); }
@media (min-width: 768px) { .home { --home-head: calc(var(--topbar) + var(--subnav)); } }
.anchor { scroll-margin-top: var(--home-head); }

.hero {
  position: relative; display: grid; align-items: center; justify-items: center; overflow: hidden;
  min-height: calc(100svh - var(--topbar) - var(--subnav)); background: #141a3c; color: var(--on-brand); text-align: center;
}
.hero__img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: 50% 0; }
/* 가운데 글이 읽히게 어둡게 덮고, 아래는 다음 구역의 남색으로 이어진다. */
.hero picture::after {
  content: ''; position: absolute; inset: 0;
  background: radial-gradient(65% 60% at 50% 50%, rgb(20 26 60 / 0.86), rgb(20 26 60 / 0.45) 70%), linear-gradient(transparent 70%, #141a3c);
}
.hero__text { position: relative; display: grid; justify-items: center; gap: 22px; padding: 48px var(--gutter); font-size: var(--fs-lead); }
.hero h1 { font-size: clamp(56px, 9vw, 132px); line-height: 1.06; font-weight: 800; letter-spacing: -0.055em; text-shadow: 0 4px 40px rgb(10 14 40 / 0.6); }
/* 첫 화면은 열릴 때 글이 차례로 올라오고 그림이 천천히 제자리를 잡는다. */
@media (prefers-reduced-motion: no-preference) {
  .hero__text > * { animation: hero-up 0.7s cubic-bezier(0.2, 0.7, 0.2, 1) backwards; }
  .hero__text > :nth-child(2) { animation-delay: 0.15s; }
  .hero__text > :nth-child(3) { animation-delay: 0.3s; }
  .hero__text > :nth-child(4) { animation-delay: 0.45s; }
  .hero__img { animation: hero-zoom 1.6s ease-out backwards; }
}
@keyframes hero-up { from { opacity: 0; transform: translateY(32px); } }
@keyframes hero-zoom { from { transform: scale(1.08); } }
/* 공식 주제명 */
.hero__topic { max-width: 20em; font-size: clamp(22px, calc(22px + (100vw - 768px) * 0.017), 36px); line-height: 1.35; font-weight: 800; letter-spacing: -0.03em; text-wrap: balance; }
.hero :focus-visible { outline-color: var(--on-brand); }

.hero__lead { margin: 0; color: #dfe3fb; }
.hero__text p { margin: 0; }
@media (max-width: 599px) { .hero__topic .wide { display: none; } }

.features, .ways { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 250px), 1fr)); gap: 16px; margin: 0; padding: 0; }
.features li, .ways article { display: grid; justify-items: center; align-content: start; gap: 10px; padding: 28px 20px; border: 1px solid var(--line); border-radius: var(--radius-card); background: var(--ground); text-align: center; }
.features__icon { display: grid; place-items: center; width: 56px; height: 56px; border-radius: 50%; background: var(--brand-tint); color: var(--brand); }
.features h3, .ways h3 { margin: 0; font-size: var(--fs-lead); }
.features p { margin: 0; color: var(--ink-2); text-wrap: balance; }
.ways { grid-template-columns: repeat(auto-fit, minmax(min(100%, 340px), 1fr)); width: min(100%, 880px); margin-inline: auto; }
.ways ol { display: grid; gap: 8px; margin: 0; padding: 0; color: var(--ink-2); }

.subnav {
  position: sticky; top: 0; z-index: 10; display: flex; justify-content: safe center; height: var(--subnav); overflow-x: auto;
  background: #141a3c; border-block: 1px solid rgb(255 255 255 / 0.12);
}
@media (min-width: 768px) { .subnav { top: var(--topbar); } }
.subnav .subnav__link { display: inline-flex; flex: none; align-items: center; padding: 0 18px; color: #c9d0f0; font-size: var(--fs-small); font-weight: 600; text-decoration: none; }
.subnav .subnav__link:hover { color: #fff; }
.subnav .subnav__link[aria-current] { color: #fff; box-shadow: inset 0 -3px 0 #fff; }
.subnav .subnav__link:focus-visible { outline-color: #fff; outline-offset: -4px; }
</style>
