<script setup>
import { computed } from 'vue'
import ExternalLink from '@/components/ExternalLink.vue'

const props = defineProps({
  ids: { type: Array, required: true },
})

const uniqueIds = computed(() => [...new Set(props.ids)])
// MAL-은 취약점이 아니라 악성 패키지로 신고된 기록이다.
const counts = computed(() => {
  const malicious = uniqueIds.value.filter((id) => id.startsWith('MAL-')).length
  const others = uniqueIds.value.length - malicious
  return [malicious && `악성 권고 ${malicious}건`, others && `취약점 기록 ${others}건`].filter(Boolean).join(', ')
})

const osvUrl = (id) => `https://osv.dev/vulnerability/${encodeURIComponent(id)}`
</script>

<template>
  <details class="more small">
    <summary>{{ counts }} 보기</summary>
    <ul class="ids">
      <li v-for="id in uniqueIds" :key="id">
        <ExternalLink :href="osvUrl(id)">{{ id }}</ExternalLink>
      </li>
    </ul>
  </details>
</template>

<style scoped>
.ids {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 16px;
}
</style>
