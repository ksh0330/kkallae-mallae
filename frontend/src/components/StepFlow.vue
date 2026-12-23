<script setup>
import AppIcon from './AppIcon.vue'

// 처음 쓰는 사람에게 순서를 보여준다. 좁으면 위에서 아래로, 넓으면 옆으로 놓는다.
defineProps({
  // [{ icon, title, text }]. text가 배열이면 적은 대로 줄을 바꾼다.
  steps: { type: Array, required: true },
})
</script>

<template>
  <ol class="flow" :style="{ '--count': steps.length }">
    <li v-for="(step, index) in steps" :key="step.title">
      <span class="flow__icon"><AppIcon :name="step.icon" :size="20" /></span>
      <span>
        <strong>{{ index + 1 }}. {{ step.title }}</strong>
        <span class="flow__text muted small" ><span v-for="line in [step.text].flat()" :key="line">{{ line }} </span></span>
      </span>
    </li>
  </ol>
</template>

<style scoped>
.flow { display: grid; gap: 16px; text-align: left; }
.flow li { display: flex; align-items: center; gap: 12px; color: var(--ink); }
.flow__icon {
  display: grid; flex: none; place-items: center; width: var(--icon-round); height: var(--icon-round);
  border-radius: 50%; background: var(--brand-tint); color: var(--brand);
}
.flow__text, .flow__text > span { display: block; }
@media (min-width: 768px) {
  .flow { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (min-width: 1012px) {
  .flow { grid-template-columns: repeat(var(--count), minmax(0, 1fr)); }
}
</style>
