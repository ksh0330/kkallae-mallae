<script setup>
import AppIcon from '@/components/AppIcon.vue'
import StepFlow from '@/components/StepFlow.vue'
import { useAuthStore } from '@/stores/auth'
import DependencyStory from './DependencyStory.vue'
import HomeDependencyMap from './HomeDependencyMap.vue'
import ResultPreview from './ResultPreview.vue'

const authStore = useAuthStore()
const HOW_STEPS = [
  { icon: 'plus', title: '프로젝트 만들기', text: '팀이 쓰는 Python 버전과 운영체제를 정합니다.' },
  { icon: 'upload', title: '파일 올리기', text: '쓰고 있는 패키지의 알려진 취약점을 찾습니다.' },
  { icon: 'users', title: '함께 결정하기', text: '새 패키지는 판정을 보고 팀에서 승인합니다.' },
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
        <div v-if="authStore.isAuthenticated" class="home-go">
          <RouterLink class="btn" :to="{ name: 'project-list' }">내 프로젝트로 가기</RouterLink>
        </div>
        <div v-else class="home-go">
          <RouterLink class="btn" :to="{ name: 'login' }">로그인</RouterLink>
          <RouterLink class="btn hero__sub" :to="{ name: 'register' }">회원가입</RouterLink>
        </div>
      </div>
    </section>

    <section class="say say--picture">
      <div class="say__text">
        <h2>
          <span>하나만 설치했는데</span> <span>여러 개가 깔렸다면</span>
        </h2>
        <p class="lines">
          <span>패키지는 특정 기능을 다시 쓸 수 있게 묶어 배포한 코드입니다. </span>
          <span>다른 패키지에 의존하는 경우가 많아, 하나만 설치해도 </span>
          <span>의존하는 패키지(의존성)까지 프로젝트에 같이 설치됩니다. </span>
        </p>
      </div>
      <HomeDependencyMap />
    </section>

    <DependencyStory />

    <section id="how" class="say how">
      <h2>사용 방법</h2>
      <StepFlow :steps="HOW_STEPS" />
    </section>

    <ResultPreview />

    <section class="say">
      <h2><span>팀에서 정한 버전,</span> <span>파일로 나눠 쓰세요</span></h2>
      <ul class="exports">
        <li>
          <AppIcon name="users" :size="28" />
          <span><strong>팀원에게는 constraints.txt</strong> 승인한 버전대로 설치하는 기준 파일입니다.</span>
        </li>
        <li>
          <AppIcon name="spark" :size="28" />
          <span><strong>AI 코딩 도구에는 AGENTS.md</strong> 팀의 버전 기준을 알려 주는 안내문입니다.</span>
        </li>
      </ul>
      <div class="home-go">
        <RouterLink v-if="authStore.isAuthenticated" class="btn btn--main" :to="{ name: 'project-list' }">내 프로젝트로 가기</RouterLink>
        <RouterLink v-else class="btn btn--main" :to="{ name: 'login' }">로그인</RouterLink>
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
.hero__text { position: relative; display: grid; gap: 22px; padding: clamp(24px, 5vw, 80px); font-size: var(--fs-lead); }
.hero h1 { font-size: clamp(52px, 5.6vw, 84px); line-height: 1.08; font-weight: 800; letter-spacing: -0.05em; }
/* 공식 주제명 */
.hero__topic { font-size: var(--fs-small); font-weight: 600; }
.hero .btn { border-color: var(--on-brand); }
.hero .hero__sub { background: transparent; color: var(--on-brand); }
.hero .hero__sub:hover { background: rgb(255 255 255 / 0.16); }
.hero :focus-visible { outline-color: var(--on-brand); }

.say { max-width: 1400px; margin-inline: auto; padding: clamp(80px, 7vw, 120px) var(--gutter); display: grid; gap: 24px; }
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
