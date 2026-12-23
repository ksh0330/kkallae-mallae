<script setup>
import { toast } from '@/composables/useToast'
import AppIcon from './AppIcon.vue'
</script>

<template>
  <div class="toast-area" role="status">
    <Transition name="toast">
      <p v-if="toast" class="toast"><AppIcon :name="toast.failed ? 'alert' : 'check'" />{{ toast.text }}</p>
    </Transition>
  </div>
</template>

<style scoped>
.toast-area { position: fixed; inset: auto 16px 32px; z-index: 30; display: flex; justify-content: center; pointer-events: none; }
.toast { display: flex; align-items: center; gap: 10px; padding: 16px 24px; border-radius: 10px; background: var(--ink); color: var(--ground); font-weight: 600; }
.toast-enter-active, .toast-leave-active { transition: opacity 0.18s, transform 0.18s; }
.toast-enter-from, .toast-leave-to { opacity: 0; transform: translateY(12px); }
@media (prefers-reduced-motion: reduce) { .toast-enter-active, .toast-leave-active { transition: none; } }
</style>
