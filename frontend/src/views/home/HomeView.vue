<script setup>
import AppIcon from '@/components/AppIcon.vue'
import StepFlow from '@/components/StepFlow.vue'
import { vReveal } from '@/composables/reveal'
import DependencyStory from './DependencyStory.vue'
import ResultPreview from './ResultPreview.vue'

const HOW_STEPS = [
  { icon: 'search', title: '고르기', text: ['쓸 패키지를 찾고', '정보와 취약점을 봅니다.'] },
  { icon: 'plus', title: '추가하기', text: ['팀 환경에 맞는지', '판정을 보고 승인합니다.'] },
  { icon: 'eye', title: '점검하기', text: ['의존성 파일을 올려', '알려진 취약점을 찾습니다.'] },
  { icon: 'refresh', title: '고치기', text: ['바꿀 버전 후보를 비교해', '파일에 적용합니다.'] },
  { icon: 'users', title: '공유하기', text: ['정한 버전을 파일로', '팀과 AI 도구에 전합니다.'] },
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
        <p class="hero__topic">AI 기반 오픈소스 의존성 분석 및 보안 취약점 대응 플랫폼</p>
        <p class="lines">
          <span>Python 프로젝트를 함께 만드는 팀이 </span>
          <span>패키지를 고르고, 점검하고, 고치는 곳입니다. </span>
        </p>
        <!-- 로그인과 회원가입은 상단에만 둔다. -->
        <div class="home-go">
          <!-- 로그인하지 않았으면 로그인한 뒤 이어서 간다. -->
          <RouterLink class="btn" :to="{ name: 'project-list' }"><AppIcon name="search" />내 프로젝트 분석하기</RouterLink>
        </div>
      </div>
    </section>

    <DependencyStory />

    <section id="how" class="say how">
      <h2 v-reveal>고르기부터 공유까지</h2>
      <StepFlow v-reveal="120" :steps="HOW_STEPS" cards />
    </section>

    <ResultPreview />

    <section class="say">
      <h2 v-reveal><span>팀에서 정한 버전,</span> <span>파일로 나눠 쓰세요</span></h2>
      <ul class="exports">
        <li v-reveal="100">
          <AppIcon name="users" :size="28" />
          <span><strong>팀원에게는 constraints.txt</strong> 승인한 버전대로 설치하는 기준 파일입니다.</span>
        </li>
        <li v-reveal="250">
          <AppIcon name="spark" :size="28" />
          <span><strong>AI 코딩 도구에는 AGENTS.md</strong> 팀의 버전 기준을 알려 주는 안내문입니다.</span>
        </li>
      </ul>
    </section>
  </div>
</template>

<style scoped>
.hero {
  position: relative; display: grid; align-items: end; overflow: hidden; margin: 12px;
  min-height: calc(100svh - 88px); border-radius: clamp(20px, 2.6vw, 40px); background: #2f3a78; color: var(--on-brand);
}
.hero__img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: 50% 0; }
/* 밝은 블록 위에서도 흰 글자가 읽히게 아래쪽을 어둡게 한다 */
.hero picture::after { content: ''; position: absolute; inset: 0; background: linear-gradient(transparent 25%, rgb(36 45 102 / 0.78) 62%); }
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
.hero__text { position: relative; display: grid; gap: 22px; padding: clamp(24px, 5vw, 80px); font-size: var(--fs-lead); }
.hero h1 { font-size: clamp(52px, 5.6vw, 84px); line-height: 1.08; font-weight: 800; letter-spacing: -0.05em; }
/* 공식 주제명 */
.hero__topic { max-width: 18em; font-size: clamp(22px, calc(22px + (100vw - 768px) * 0.017), 36px); line-height: 1.35; font-weight: 800; letter-spacing: -0.03em; text-wrap: balance; }
.hero .btn { border-color: var(--on-brand); }
.hero :focus-visible { outline-color: var(--on-brand); }

.say { max-width: var(--frame); margin-inline: auto; padding: clamp(80px, 7vw, 120px) var(--gutter); display: grid; gap: 24px; }
.say { font-size: var(--fs-lead); }
.say h2 { font-size: clamp(34px, 3.6vw, 54px); line-height: 1.22; font-weight: 800; letter-spacing: -0.045em; }
.say h2 span { display: block; }
.say p, .exports { color: var(--ink-2); }
.exports { display: grid; gap: 20px; }
.exports li { display: flex; gap: 14px; }
.exports .app-icon, .exports strong { color: var(--brand); }
.exports strong { display: block; }

.how { gap: 32px; padding-bottom: 0; scroll-margin-top: var(--topbar); }

@media (min-aspect-ratio: 1/1) {
  .hero__img { object-position: 72% 50%; }
  .hero picture::after { background: linear-gradient(80deg, rgb(36 45 102 / 0.6) 20%, transparent 60%); }
}
@media (max-width: 767px) { .hero { min-height: calc(100svh - 128px); } }
</style>
