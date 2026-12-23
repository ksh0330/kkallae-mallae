<script setup>
import AppIcon from './AppIcon.vue'

// 새 창으로 여는 외부 링크
defineProps({
  href: { type: String, required: true },
})
</script>

<template>
  <a :href="href" target="_blank" rel="noopener noreferrer"
    ><slot /><AppIcon class="external" name="external" :size="16" label="새 창에서 열기"
  /></a>
</template>

<style scoped>
.external {
  margin-left: 4px;
  vertical-align: -3px;
}
</style>
