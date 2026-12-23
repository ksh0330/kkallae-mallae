<script setup>
// 예시의 패키지 관계와 취약점은 PyPI와 OSV에서 확인한 값이다 (2026-12-22, requests 2.34.2, urllib3 2.5.0은 2.8.0에서 모두 수정).
// 화면 공유로 볼 때 끊기지 않도록 움직임 없이 장면마다 완성된 그림을 보여준다.
const AT_BOTTOM = { transform: 'translateY(25.8%) scale(0.965)' } // 맨 위 칸 그림을 바닥으로 내린다.
const PULLED_OUT = { transform: 'translate(-1.6%, 5.4%) scale(1.025)' }

// blocks는 뒤에서 앞으로 겹치는 순서
const steps = [
  {
    title: ['AI가 requests를', '써 보라고 합니다'],
    text: ['웹에서 자료를 가져올 때', '많이 쓰는 Python 패키지입니다.'],
    blocks: [{ file: 'shadow' }, { file: 'requests', style: AT_BOTTOM }],
  },
  {
    title: ['설치했더니 네 개가', '같이 깔렸습니다'],
    text: ['requests가 작동하려면 인터넷 연결과', '인증서 확인을 맡는 패키지도 필요합니다.'],
    blocks: ['shadow', 'charset-normalizer', 'idna', 'certifi', 'urllib3', 'requests'].map((file) => ({ file })),
  },
  {
    title: ['urllib3에서', '취약점이 발견됐습니다'],
    text: ['2.5.0 버전에 알려진 보안 결함이 있어,', '2.8.0으로 변경해 해결했습니다.'],
    blocks: [
      ...['shadow', 'charset-normalizer', 'idna', 'certifi'].map((file) => ({ file })),
      { file: 'urllib3-alert', style: PULLED_OUT },
      { file: 'requests' },
    ],
  },
]
</script>

<template>
  <section class="story" aria-label="패키지 하나를 추가할 때 생기는 일">
    <ol>
      <li v-for="(step, index) in steps" :key="index" class="story__step">
        <div class="story__text">
          <h2 class="home-title">
            <span v-for="line in step.title" :key="line">{{ line + ' ' }}</span>
          </h2>
          <p class="lines">
            <span v-for="line in step.text" :key="line">{{ line + ' ' }}</span>
          </p>
        </div>
        <div class="story__scene">
          <img
            v-for="{ file, style } in step.blocks"
            :key="file"
            :src="`/images/home-block-${file}.webp`"
            :style="style"
            width="1296"
            height="1152"
            alt=""
          />
        </div>
      </li>
    </ol>
  </section>
</template>

<style scoped>
.story { overflow: hidden; background: linear-gradient(#d6dcf3, #eef1ff); }
.story__step {
  display: grid; align-items: center; gap: 24px; max-width: 1500px; margin-inline: auto;
  padding: 56px clamp(24px, 6vw, 90px); font-size: var(--fs-lead);
}
.story__text { display: grid; gap: 20px; }
.story__text .home-title span { display: block; }
.story__scene { position: relative; width: 100%; max-width: 660px; aspect-ratio: 9 / 8; margin-inline: auto; }
.story__scene img { position: absolute; inset: 0; width: 100%; height: 100%; }
@media (min-width: 1012px) {
  .story__step { grid-template-columns: minmax(0, 1fr) minmax(0, 1.1fr); padding-block: 40px; }
  /* 그림 둘레의 빈 여백만큼 당겨서 블록을 크게 보여준다. */
  .story__scene { width: 125%; max-width: none; margin: -9% -12.5%; }
}
</style>
