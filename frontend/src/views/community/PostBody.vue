<script setup>
import { computed } from 'vue'
import CodeBlock from '@/components/CodeBlock.vue'
import { bodyParts } from './bodyParts'

const props = defineProps({
  body: { type: String, required: true },
})
const parts = computed(() => bodyParts(props.body))
</script>

<template>
  <div class="content">
    <template v-for="(part, index) in parts" :key="index">
      <CodeBlock v-if="part.code !== undefined" :code="part.code" :filename="part.language || '코드'" />
      <p v-else>{{ part.text }}</p>
    </template>
  </div>
</template>

<style scoped>
.content { display: grid; grid-template-columns: minmax(0, 1fr); gap: 10px; }
.content p { white-space: pre-wrap; overflow-wrap: anywhere; }
</style>
