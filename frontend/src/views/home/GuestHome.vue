<script setup>
import DependencyStory from './DependencyStory.vue'
import VerdictWords from './VerdictWords.vue'
</script>

<template>
  <div class="home">
    <section class="hero">
      <picture>
        <source media="(min-aspect-ratio: 1/1)" srcset="/images/home-hero.webp" />
        <img class="hero__img" src="/images/home-hero-mobile.webp" alt="" fetchpriority="high" />
      </picture>
      <div class="hero__text">
        <h1>깔기 전에<br />확인하세요</h1>
        <p>AI가 추천한 Python 패키지가<br />우리 팀 프로젝트에 맞는지 봅니다.</p>
        <div class="home-go">
          <RouterLink class="btn" :to="{ name: 'login' }">로그인</RouterLink>
          <RouterLink class="btn hero__sub" :to="{ name: 'register' }">회원가입</RouterLink>
        </div>
      </div>
    </section>

    <section class="say">
      <h2>
        <span class="home-rise">함께 설치되는지.</span>
        <span class="home-rise">알려진 보안 문제가 있는지.</span>
        <span class="home-rise">설치하기 전에 확인합니다.</span>
      </h2>
      <p class="home-rise">패키지는 다른 사람이 만들어 둔 코드 묶음입니다. 팀이 쓰는 Python 버전과 운영체제를 정하고 지금 쓰는 패키지 목록(requirements.txt)을 올리면, 새 패키지를 더했을 때 어떻게 되는지 미리 계산합니다.</p>
    </section>

    <DependencyStory />

    <section class="verdicts">
      <h2 class="home-title"><span class="home-rise">그래서 네 가지로</span> <span class="home-rise">알려 드립니다</span></h2>
      <VerdictWords />
    </section>

    <section class="say">
      <h2><span class="home-rise">결정은 팀원이 합니다.</span></h2>
      <p class="home-rise">승인한 패키지는 설치 기준 파일(constraints.txt)과 AI에게 줄 안내문(AGENTS.md)으로 내보냅니다. 팀원과 AI가 같은 기준을 씁니다.</p>
      <div class="home-go">
        <RouterLink class="btn btn--main" :to="{ name: 'login' }">로그인</RouterLink>
        <RouterLink class="btn" :to="{ name: 'package-list' }">패키지 둘러보기</RouterLink>
      </div>
    </section>
  </div>
</template>

<style scoped>
.hero {
  position: relative; display: grid; align-items: end; overflow: hidden; margin: 12px;
  min-height: calc(100svh - 88px); border-radius: clamp(20px, 2.6vw, 40px); background: #2f3a78; color: var(--on-brand);
}
.hero__img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: 50% 0; }
.hero__text { position: relative; display: grid; gap: 22px; padding: clamp(24px, 5vw, 80px); font-size: clamp(18px, 1.7vw, 24px); }
.hero h1 { font-size: clamp(52px, 8.6vw, 132px); line-height: 1.08; font-weight: 800; letter-spacing: -0.05em; }
.hero .btn { border-color: var(--on-brand); }
.hero .hero__sub { background: transparent; color: var(--on-brand); }
.hero .hero__sub:hover { background: rgb(255 255 255 / 0.16); }
.hero :focus-visible { outline-color: var(--on-brand); }

.say, .verdicts { max-width: 1400px; margin-inline: auto; padding: clamp(110px, 16vw, 240px) var(--gutter); display: grid; gap: 32px; }
.say { font-size: clamp(18px, 1.7vw, 24px); }
.say h2 { font-size: clamp(34px, 6.4vw, 100px); line-height: 1.22; font-weight: 800; letter-spacing: -0.045em; }
.say h2 span, .verdicts h2 span { display: block; }
.say p { max-width: 30em; text-wrap: pretty; color: var(--ink-2); }
.verdicts { gap: 48px; padding-bottom: 0; }

@media (min-aspect-ratio: 1/1) { .hero__img { object-position: 72% 50%; } }
@media (max-width: 767px) { .hero { min-height: calc(100svh - 128px); } }
@media (prefers-reduced-motion: no-preference) {
  .hero__text > * { animation: rise 0.8s cubic-bezier(0.2, 0.7, 0.2, 1) backwards; }
  .hero__text > :nth-child(2) { animation-delay: 0.12s; }
  .hero__text > :nth-child(3) { animation-delay: 0.22s; }

  /* 지원하지 않는 브라우저에서는 움직임 없이 그대로 보인다 */
  @supports ((animation-timeline: view()) and (animation-range: entry)) {
    .hero__img { animation: drift linear both; animation-timeline: view(); animation-range: exit; }
  }
}
@keyframes rise { from { opacity: 0; transform: translateY(36px); } }
@keyframes drift { to { transform: scale(1.08); } }
</style>
