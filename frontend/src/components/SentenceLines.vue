<script setup>
import { computed } from 'vue'

// 여러 문장을 한 문장에 한 줄씩 보여준다. '3.11.9'처럼 뒤에 공백이 없는 점에서는 나누지 않는다.
const props = defineProps({
  text: { type: String, required: true },
})
const sentences = computed(() => props.text.match(/\S.*?(?:[.?!](?=\s|$)|$)/gs) ?? [])
</script>

<template>
  <span v-for="(sentence, index) in sentences" :key="index" class="sentence">{{ sentence + ' ' }}</span>
</template>

<style scoped>
.sentence {
  display: block;
}
</style>
