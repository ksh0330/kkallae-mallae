<script setup>
import { aiKey } from '@/api/aiKey'
</script>

<template>
  <!-- AI를 부르는 버튼 안에 둔다. 누를 때마다 한도에서 1회 줄어든다. 내 키를 쓰면 줄지 않는다. -->
  <small v-if="aiKey" class="ai-use">내 키<span class="sr-only"> 사용</span></small>
  <small v-else class="ai-use">1회<span class="sr-only"> 사용</span></small>
</template>

<style scoped>
.ai-use {
  flex: none;
  white-space: nowrap;
  padding: 0 6px;
  border: 1px solid currentColor;
  border-radius: 99px;
  font-size: 12px;
  font-weight: 600;
  line-height: 1.5;
  opacity: 0.8;
}
</style>
