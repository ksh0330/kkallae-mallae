<script setup>
// requests를 설치할 때 쌓이는 블록 그림. 단계가 바뀔 때만 짧게 움직인다.
defineProps({
  // 0: 아직 없음, 1: requests만, 2: 네 개가 더 들어옴, 3: 취약한 urllib3를 왼쪽으로 빼냄
  stage: { type: Number, required: true },
})
// 뒤에서 앞으로 겹치는 순서
const blocks = ['shadow', 'charset-normalizer', 'idna', 'certifi', 'urllib3', 'urllib3-alert', 'requests']
</script>

<template>
  <div class="scene" :class="`scene--${stage}`">
    <img
      v-for="file in blocks"
      :key="file"
      :class="`block-${file}`"
      :src="`/images/home-block-${file}.webp`"
      width="1296"
      height="1152"
      alt=""
    />
  </div>
</template>

<style scoped>
/* 위치는 그림 크기에 대한 %이고, 방향은 블록 그림의 원근에 맞춘 값이다. */
.scene { position: relative; aspect-ratio: 9 / 8; }
.scene img { position: absolute; inset: 0; width: 100%; height: 100%; transition: transform 0.7s cubic-bezier(0.2, 1.25, 0.35, 1), opacity 0.45s ease-out; }
.scene--0 img { opacity: 0; }
.scene--0 .block-requests { transform: translateY(-4%) scale(0.965); }
.block-urllib3-alert { opacity: 0; }
.scene--1 .block-requests { transform: translateY(25.8%) scale(0.965); }
.scene--1 img:not(.block-shadow, .block-requests) { opacity: 0; }
/* 아래에서부터 차례로 쌓인다. */
.scene--2 .block-certifi { transition-delay: 0.1s; }
.scene--2 .block-idna { transition-delay: 0.2s; }
.scene--2 .block-charset-normalizer { transition-delay: 0.3s; }
.scene--1 :is(.block-charset-normalizer, .block-certifi), .scene--0 :is(.block-charset-normalizer, .block-certifi) { transform: translate(20%, -24%); }
.scene--1 :is(.block-idna, .block-urllib3, .block-urllib3-alert), .scene--0 :is(.block-idna, .block-urllib3, .block-urllib3-alert) { transform: translate(-10%, -26%); }
/* 아래 블록의 이름을 가리지 않게 줄을 따라 왼쪽으로만 뺀다. */
.scene--3 :is(.block-urllib3, .block-urllib3-alert) { transform: translate(-13%, 2%); }
.scene--3 .block-urllib3-alert { opacity: 1; }
@media (prefers-reduced-motion: reduce) { .scene img { transition: none; } }
</style>
