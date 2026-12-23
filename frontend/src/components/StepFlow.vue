<script setup>
import AppIcon from './AppIcon.vue'

// 처음 쓰는 사람에게 순서를 보여준다. 좁으면 위에서 아래로, 넓으면 옆으로 놓는다.
defineProps({
  // [{ icon, title, text }]. text가 배열이면 적은 대로 줄을 바꾼다.
  steps: { type: Array, required: true },
  // 홈처럼 크게 보여줄 때 쓴다. 너비와 높이가 같은 카드로 놓는다.
  cards: { type: Boolean, default: false },
})
</script>

<template>
  <ol class="flow" :class="{ 'flow--cards': cards }" :style="{ '--count': steps.length }">
    <li v-for="(step, index) in steps" :key="step.title">
      <span class="flow__icon"><AppIcon :name="step.icon" :size="cards ? 34 : 20" /></span>
      <span>
        <strong>{{ index + 1 }}. {{ step.title }}</strong>
        <span class="flow__text muted" :class="{ small: !cards }"><span v-for="line in [step.text].flat()" :key="line">{{ line }} </span></span>
      </span>
    </li>
  </ol>
</template>

<style scoped>
.flow { display: grid; gap: 16px; text-align: left; }
.flow li { display: flex; gap: 12px; color: var(--ink); }
.flow__icon {
  display: grid; flex: none; place-items: center; width: var(--icon-round); height: var(--icon-round);
  border-radius: 50%; background: var(--brand-tint); color: var(--brand);
}
.flow__text, .flow__text > span { display: block; }
.flow--cards { display: flex; flex-wrap: wrap; gap: 16px; }
.flow--cards li { flex: 1 1 15rem; flex-direction: column; gap: 16px; padding: 16px; border-radius: var(--radius-card); background: var(--brand-tint); }
.flow--cards .flow__icon { width: 72px; height: 72px; background: var(--ground); }
.flow--cards strong { font-size: clamp(20px, calc(20px + (100vw - 768px) * 0.0096), 28px); line-height: 1.35; }
.flow--cards .flow__text { margin-top: 8px; font-size: var(--fs-body); }
/* 홈처럼 reveal로 감싼 카드는 하나씩 올라오고, 마우스를 올리면 살짝 뜬다. */
.flow--cards li { transition: transform 0.2s, box-shadow 0.2s; }
.flow--cards li:hover { transform: translateY(-6px); box-shadow: 0 12px 28px rgb(70 83 155 / 0.18); }
@media (prefers-reduced-motion: no-preference) {
  .flow--cards.reveal--in li { animation: card-in 0.6s cubic-bezier(0.2, 0.8, 0.2, 1) backwards; }
  .flow--cards.reveal--in li:nth-child(2) { animation-delay: 0.12s; }
  .flow--cards.reveal--in li:nth-child(3) { animation-delay: 0.24s; }
  .flow--cards.reveal--in li:nth-child(4) { animation-delay: 0.36s; }
  .flow--cards.reveal--in li:nth-child(5) { animation-delay: 0.48s; }
}
@keyframes card-in { from { opacity: 0; transform: translateY(48px); } }
@media (min-width: 768px) {
  .flow { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (min-width: 1012px) {
  .flow { grid-template-columns: repeat(var(--count), minmax(0, 1fr)); }
}
/* 카드가 여러 개면 좁은 화면에서는 두 줄로 두고, 넉넉할 때만 한 줄에 놓는다. */
@media (min-width: 1280px) {
  .flow--cards li { flex-basis: 0; }
}
</style>
