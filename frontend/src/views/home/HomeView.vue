<script setup>
import AppIcon from '@/components/AppIcon.vue'
import { vReveal } from '@/composables/reveal'
import DependencyStory from './DependencyStory.vue'
import HomeFaq from './HomeFaq.vue'
import HomeFlow from './HomeFlow.vue'
import HomeSection from './HomeSection.vue'

// 기능마다 한 줄씩만 적는다.
const FEATURES = [
  { icon: 'search', label: 'SEARCH', to: '/packages', title: '패키지 검색', text: '이름이나 용도로 찾고 취약점 기록을 봅니다.' },
  { icon: 'upload', label: 'ANALYZE', to: '/projects', title: '의존성 파일 분석', text: 'requirements.txt, pyproject.toml, uv.lock 등을 읽습니다.' },
  { icon: 'refresh', label: 'UPGRADE', to: '/projects', title: '버전 변경안', text: '함께 설치되는 버전 후보를 계산합니다.' },
  { icon: 'spark', label: 'AI GUIDE', to: '/projects', title: 'AI 추천과 설명', text: '패키지를 추천하고 결과를 쉽게 풀어 줍니다.' },
  { icon: 'users', label: 'APPROVE', to: '/projects', title: '요청 승인', text: '새 패키지는 판정을 보고 함께 정합니다.' },
  { icon: 'file', label: 'EXPORT', to: '/projects', title: '버전 파일 내보내기', text: 'constraints.txt와 AGENTS.md를 만듭니다.' },
  { icon: 'check', label: 'GITIGNORE', to: '/gitignore', title: '.gitignore 만들기', text: '올리면 안 되는 파일 목록을 만듭니다.' },
  { icon: 'comment', label: 'COMMUNITY', to: '/community', title: '커뮤니티', text: '설치하고 대응한 경험을 나눕니다.' },
]
const WAYS = [
  { image: 'solo', title: '혼자 쓸 때', steps: ['프로젝트를 만들고 파일을 올립니다.', '취약한 패키지를 확인합니다.', '바꿀 버전을 골라 적용합니다.'] },
  { image: 'team', title: '팀과 함께 쓸 때', steps: ['사용자명이나 이메일로 팀원을 초대합니다.', '새 패키지는 요청하고 승인합니다.', '정한 버전을 파일로 나눠 씁니다.'] },
]
</script>

<template>
  <div class="home">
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

    <DependencyStory />

    <div id="how" class="anchor">
      <HomeSection title="세 단계면 됩니다" lead="단계를 누르면 그때 보이는 화면이 나옵니다.">
        <HomeFlow v-reveal="120" />
      </HomeSection>
    </div>

    <HomeSection class="dark" title="깔래말래는 이런 일을 해요" lead="의존성 분석부터 취약점 대응까지. 판정은 PyPI와 OSV의 데이터로 합니다.">
      <ul class="features">
        <li v-for="(feature, index) in FEATURES" :key="feature.title" v-reveal="(index % 4) * 100">
          <RouterLink class="features__card" :to="feature.to">
            <span class="features__icon"><AppIcon :name="feature.icon" :size="40" /></span>
            <p class="features__label">{{ feature.label }}</p>
            <h3>{{ feature.title }}</h3>
            <p>{{ feature.text }}</p>
          </RouterLink>
        </li>
      </ul>
    </HomeSection>

    <HomeSection title="혼자서도, 팀으로도" lead="팀원을 초대하지 않아도 모든 분석을 쓸 수 있습니다.">
      <div class="ways">
        <article v-for="(way, index) in WAYS" :key="way.title" v-reveal="index * 150">
          <img :src="`/images/home-${way.image}.webp`" width="960" height="720" alt="" loading="lazy" />
          <h3>{{ way.title }}</h3>
          <ol>
            <li v-for="step in way.steps" :key="step">{{ step }}</li>
          </ol>
        </article>
      </div>
    </HomeSection>

    <HomeSection title="자주 묻는 질문" tint>
      <HomeFaq v-reveal />
    </HomeSection>
  </div>
</template>

<style scoped>
.home { --home-head: var(--topbar); }
.anchor { scroll-margin-top: var(--home-head); }

.hero {
  position: relative; display: grid; align-items: center; justify-items: center; overflow: hidden;
  min-height: calc(100svh - var(--topbar)); background: #141a3c; color: var(--on-brand); text-align: center;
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

.features, .ways { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr)); gap: 16px; margin: 0; padding: 0; list-style: none; }
.features li { display: grid; }
.features__card {
  display: grid; justify-items: start; align-content: start; gap: 8px; padding: 28px 24px; border: 1px solid rgb(255 255 255 / 0.16);
  border-radius: 16px; background: linear-gradient(160deg, rgb(255 255 255 / 0.09), rgb(255 255 255 / 0.03));
  transition: transform 0.4s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.3s;
}
.features__card { color: inherit; text-decoration: none; }
.features__card:focus-visible { outline-color: #fff; }
.features__card:hover { transform: translateY(-8px); border-color: var(--brand-soft); }
.features__card:hover .features__icon { transform: scale(1.12) rotate(-6deg); }
.features__icon { display: block; margin-bottom: 8px; color: #aab6f5; transition: transform 0.4s cubic-bezier(0.22, 1, 0.36, 1); }
.features h3, .ways h3 { margin: 0; font-size: var(--fs-lead); }
.features p { margin: 0; color: #c9d0f0; }
.features .features__label { color: #aab6f5; font-size: var(--fs-tag); font-weight: 800; letter-spacing: 0.06em; }
.dark { background: #141a3c; color: #fff; }
.dark :deep(.home-section__head p) { color: #c9d0f0; }

/* 그림의 흰 바탕이 그대로 이어지게 테두리 없이 놓는다. */
.ways { grid-template-columns: repeat(auto-fit, minmax(min(100%, 340px), 1fr)); gap: 32px; width: min(100%, 960px); margin-inline: auto; }
.ways article { display: grid; justify-items: center; align-content: start; gap: 12px; text-align: center; }
.ways img { width: min(100%, 420px); height: auto; }
.ways ol { display: grid; gap: 8px; margin: 0; padding: 0; color: var(--ink-2); list-style: none; }
/* 그림은 천천히 떠 있는 듯 움직인다. */
@media (prefers-reduced-motion: no-preference) {
  .ways img { animation: float 6s ease-in-out infinite; }
  .ways article:nth-child(2) img { animation-delay: -3s; }
}
@keyframes float { 50% { transform: translateY(-10px); } }
@media (prefers-reduced-motion: reduce) {
  .features__card, .features__icon { transition: none; }
  .features__card:hover, .features__card:hover .features__icon { transform: none; }
}
</style>
