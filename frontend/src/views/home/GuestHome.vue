<script setup>
import DependencyStory from './DependencyStory.vue'
import ScreenDemo from './ScreenDemo.vue'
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
        <p>AI가 추천한 Python 패키지,<br />설치하기 전에 먼저 확인해 보세요.</p>
        <div class="home-go">
          <RouterLink class="btn" :to="{ name: 'login' }">로그인</RouterLink>
          <RouterLink class="btn hero__sub" :to="{ name: 'register' }">회원가입</RouterLink>
        </div>
      </div>
    </section>

    <section class="say">
      <h2>
        <span class="home-rise">하나만 설치했는데</span> <span class="home-rise">여러 개가 깔렸다면</span>
      </h2>
      <p class="home-rise">패키지는 누군가 만들어 공개한 코드 묶음입니다. 다른 패키지가 있어야 작동하는 것도 많아서, 내가 고르지 않은 패키지까지 프로젝트에 들어오곤 합니다.</p>
    </section>

    <DependencyStory />

    <ScreenDemo />

    <section class="say">
      <h2><span class="home-rise">팀에서 정한 버전,</span> <span class="home-rise">파일로 나눠 쓰세요</span></h2>
      <p class="home-rise">승인한 패키지는 설치 기준 파일(constraints.txt)로 내려받아 팀원과 나눌 수 있습니다. AI 코딩 도구에 붙여 넣을 안내문(AGENTS.md)도 만들어 줍니다.</p>
      <div class="home-go">
        <RouterLink class="btn btn--main" :to="{ name: 'login' }">로그인</RouterLink>
        <RouterLink class="btn" :to="{ name: 'package-list' }">패키지 찾아보기</RouterLink>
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
/* 밝은 블록 위에서도 흰 글자가 읽히게 아래쪽을 어둡게 한다 */
.hero picture::after { content: ''; position: absolute; inset: 0; background: linear-gradient(transparent 25%, rgb(36 45 102 / 0.78) 62%); }
.hero__text { position: relative; display: grid; gap: 22px; padding: clamp(24px, 5vw, 80px); font-size: clamp(18px, 1.7vw, 24px); }
.hero h1 { font-size: clamp(52px, 8.6vw, 132px); line-height: 1.08; font-weight: 800; letter-spacing: -0.05em; }
.hero .btn { border-color: var(--on-brand); }
.hero .hero__sub { background: transparent; color: var(--on-brand); }
.hero .hero__sub:hover { background: rgb(255 255 255 / 0.16); }
.hero :focus-visible { outline-color: var(--on-brand); }

.say { max-width: 1400px; margin-inline: auto; padding: clamp(110px, 16vw, 240px) var(--gutter); display: grid; gap: 32px; }
.say { font-size: clamp(18px, 1.7vw, 24px); }
.say h2 { font-size: clamp(34px, 6.4vw, 100px); line-height: 1.22; font-weight: 800; letter-spacing: -0.045em; }
.say h2 span { display: block; }
.say p { max-width: 30em; text-wrap: pretty; color: var(--ink-2); }

@media (min-aspect-ratio: 1/1) {
  .hero__img { object-position: 72% 50%; }
  .hero picture::after { background: linear-gradient(80deg, rgb(36 45 102 / 0.6) 20%, transparent 60%); }
}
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
