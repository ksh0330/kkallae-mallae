<script setup>
import AppIcon from './AppIcon.vue'

// 화면 맨 위에서 상위 화면으로 돌아가는 링크
defineProps({
  to: { type: Object, required: true },
})
</script>

<template>
  <p>
    <RouterLink class="back" :to="to"><AppIcon name="chevron-left" /><span><slot /></span></RouterLink>
  </p>
</template>

<style scoped>
.back {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  min-height: 44px;
  color: var(--ink-2);
  font-weight: 600;
  text-decoration: none;
}
.back:hover { color: var(--brand); }
</style>
