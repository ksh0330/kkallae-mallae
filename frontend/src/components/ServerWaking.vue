<script setup>
import { isWaking } from '@/api/wake'
</script>

<template>
  <div class="waking-area" role="status">
    <p v-if="isWaking" class="waking">
      <span class="spinner" aria-hidden="true" />
      <span>쉬던 서버를 깨우고 있습니다. 1분쯤 걸리며, 준비되면 자동으로 이어집니다.</span>
    </p>
  </div>
</template>

<style scoped>
.waking-area { position: fixed; inset: auto 16px 20px; z-index: 30; display: flex; justify-content: center; pointer-events: none; }
.waking { display: flex; align-items: center; gap: 12px; margin: 0; padding: 12px 20px; border-radius: 16px; background: #141a3c; color: #fff; font: 600 16px/1.5 var(--font-sans); box-shadow: 0 4px 16px rgb(23 33 43 / 0.2); }
.waking .spinner { flex: none; }
</style>
