<script setup>
import { toast } from '@/composables/useToast'
import AppIcon from './AppIcon.vue'
</script>

<template>
  <div class="toast-area" role="status">
    <Transition name="toast">
      <p v-if="toast" class="toast" :class="{ 'toast--failed': toast.failed }"><AppIcon :name="toast.failed ? 'alert' : 'check'" />{{ toast.text }}</p>
    </Transition>
  </div>
</template>

<style scoped>
.toast-area { position: fixed; inset: calc(var(--topbar) + 12px) 16px auto; z-index: 30; display: flex; justify-content: center; pointer-events: none; }
.toast { display: flex; align-items: center; gap: 10px; margin: 0; padding: 10px 22px; border-radius: 99px; background: var(--pass-bg); color: var(--pass); font: 600 16px/1.5 var(--font-sans); box-shadow: 0 4px 16px rgb(23 33 43 / 0.12); }
.toast--failed { background: var(--block-bg); color: var(--block); }
.toast-enter-active, .toast-leave-active { transition: opacity 0.18s, transform 0.18s; }
.toast-enter-from, .toast-leave-to { opacity: 0; transform: translateY(-12px); }
@media (prefers-reduced-motion: reduce) { .toast-enter-active, .toast-leave-active { transition: none; } }
</style>
