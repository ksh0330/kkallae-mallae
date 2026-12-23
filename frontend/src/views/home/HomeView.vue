<script setup>
import AppIcon from '@/components/AppIcon.vue'
import StepFlow from '@/components/StepFlow.vue'
import { vReveal } from '@/composables/reveal'
import { useAuthStore } from '@/stores/auth'
import DependencyStory from './DependencyStory.vue'
import HomeDependencyMap from './HomeDependencyMap.vue'
import ResultPreview from './ResultPreview.vue'

const authStore = useAuthStore()
const HOW_STEPS = [
  { icon: 'plus', title: '프로젝트 만들기', text: ['팀이 쓰는 Python 버전과', '운영체제를 정합니다.'] },
  { icon: 'upload', title: '파일 올리기', text: ['쓰고 있는 패키지의', '알려진 취약점을 찾습니다.'] },
  { icon: 'users', title: '함께 결정하기', text: ['새 패키지는 판정을 보고', '팀에서 승인합니다.'] },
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
        <p class="lines">
          <span>Python 패키지를 설치하기 전에, </span>
          <span>우리 프로젝트에 맞는 버전인지와 </span>
          <span>알려진 취약점이 있는지 확인합니다. </span>
        </p>
        <p class="hero__topic">AI 기반 오픈소스 의존성 분석 및 보안 취약점 대응 플랫폼</p>
        <!-- 로그인과 회원가입은 상단에만 둔다. -->
        <div class="home-go">
          <RouterLink v-if="authStore.isAuthenticated" class="btn" :to="{ name: 'project-list' }">내 프로젝트로 가기</RouterLink>
          <RouterLink v-else class="btn" :to="{ name: 'package-list' }"><AppIcon name="search" />패키지 검색</RouterLink>
        </div>
      </div>
    </section>

    <section class="say say--picture">
      <div v-reveal class="say__text">
        <h2>
          <span>하나만 설치했는데</span> <span>여러 개가 깔렸다면</span>
        </h2>
        <p class="lines">
          <span>패키지는 특정 기능을 다시 쓸 수 있게 묶어 배포한 코드입니다. </span>
          <span>다른 패키지에 의존하는 경우가 많아, 하나만 설치해도 </span>
          <span>의존하는 패키지(의존성)까지 프로젝트에 같이 설치됩니다. </span>
        </p>
      </div>
      <HomeDependencyMap v-reveal="150" />
    </section>

    <DependencyStory />

    <section id="how" class="say how">
      <h2 v-reveal>사용 방법</h2>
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
.hero__topic { font-size: var(--fs-small); font-weight: 600; }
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

.say__text { display: grid; gap: 24px; }
.how { gap: 32px; padding-bottom: 0; scroll-margin-top: var(--topbar); }
@media (min-width: 1012px) {
  .say--picture { grid-template-columns: minmax(0, 1fr) min(46%, 640px); align-items: center; gap: 48px; }
}

@media (min-aspect-ratio: 1/1) {
  .hero__img { object-position: 72% 50%; }
  .hero picture::after { background: linear-gradient(80deg, rgb(36 45 102 / 0.6) 20%, transparent 60%); }
}
@media (max-width: 767px) { .hero { min-height: calc(100svh - 128px); } }
</style>
