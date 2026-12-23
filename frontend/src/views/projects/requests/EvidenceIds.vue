<script setup>
import { computed } from 'vue'
import ExternalLink from '@/components/ExternalLink.vue'
import { countAdvisories } from '@/views/analysis/labels'

const props = defineProps({
  ids: { type: Array, required: true },
})

const uniqueIds = computed(() => [...new Set(props.ids)])
// MAL-은 취약점이 아니라 악성 패키지로 신고된 기록이다.
const counts = computed(() => {
  const malicious = uniqueIds.value.filter((id) => id.startsWith('MAL-')).length
  // GHSA와 PYSEC에 따로 올라 있는 같은 취약점은 하나로 센다.
  const others = countAdvisories(null, uniqueIds.value.filter((id) => !id.startsWith('MAL-')))
  return [malicious && `악성 권고 ${malicious}건`, others && `취약점 ${others}개`].filter(Boolean).join(', ')
})

const osvUrl = (id) => `https://osv.dev/vulnerability/${encodeURIComponent(id)}`
</script>

<template>
  <details class="more small">
    <summary>{{ counts }} 보기<template v-if="uniqueIds.length > 1"> (기록 {{ uniqueIds.length }}건)</template></summary>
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
