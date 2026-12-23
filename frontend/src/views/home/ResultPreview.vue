<script setup>
import { vReveal } from '@/composables/reveal'
</script>

<template>
  <section class="preview">
    <div v-reveal class="preview__text">
      <h2 class="home-title">취약점이 있는 패키지를 찾고, 바꿀 버전을 비교합니다</h2>
      <p class="lines">
        <span>의존성 파일(requirements.txt 등)을 올리면 알려진 취약점이 있는 패키지를 찾습니다. </span>
        <span>팀이 쓰는 환경에서 같이 설치되는 버전도 계산해 보여 줍니다. </span>
      </p>
    </div>
    <!-- 실제 서비스의 분석 결과 화면에서 핵심 부분만 잘랐다 (2026-12-23, 예시 프로젝트). -->
    <div class="preview__screens">
      <figure v-reveal>
        <img
          src="/images/home-result.webp"
          width="1600"
          height="386"
          loading="lazy"
          alt="분석 결과. 패키지 4개 중 3개에서 알려진 취약점을 찾았고, 1개에서는 찾지 못했다."
        />
      </figure>
      <figure v-reveal="150">
        <img
          src="/images/home-plans.webp"
          width="1600"
          height="716"
          loading="lazy"
          alt="버전 변경 두 가지 안. django 5.2.9는 5.2.20, requests 2.32.3은 2.33.0, urllib3 2.5.0은 2.8.0이 후보다."
        />
      </figure>
      <p>계산해서 찾은 후보입니다. 코드가 그대로 동작하는지는 테스트로 확인하세요.</p>
    </div>
  </section>
</template>

<style scoped>
.preview { display: grid; gap: 40px; max-width: var(--frame); margin-inline: auto; padding: clamp(80px, 7vw, 120px) var(--gutter) 0; font-size: var(--fs-lead); }
.preview__text { display: grid; gap: 20px; }
.preview__text p { color: var(--ink-2); }
.preview__screens {
  display: grid; gap: clamp(10px, 1.6vw, 24px); padding: clamp(10px, 2vw, 32px);
  border-radius: clamp(16px, 2.2vw, 32px); background: #d6dcf3; font-size: var(--fs-small);
}
.preview figure { margin: 0; overflow: hidden; border-radius: 10px; background: var(--ground); }
.preview img { display: block; width: 100%; height: auto; }
</style>
