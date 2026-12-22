<script setup>
import { computed } from 'vue'
import ExternalLink from '@/components/ExternalLink.vue'

const VISIBLE_COUNT = 3

const props = defineProps({
  ids: { type: Array, required: true },
})

const uniqueIds = computed(() => [...new Set(props.ids)])
const visible = computed(() => uniqueIds.value.slice(0, VISIBLE_COUNT))
const rest = computed(() => uniqueIds.value.slice(VISIBLE_COUNT))

const osvUrl = (id) => `https://osv.dev/vulnerability/${encodeURIComponent(id)}`
</script>

<template>
  <div class="small">
    <p>취약점 기록 {{ uniqueIds.length }}건</p>
    <ul class="ids">
      <li v-for="id in visible" :key="id">
        <ExternalLink :href="osvUrl(id)">{{ id }}</ExternalLink>
      </li>
    </ul>
    <details v-if="rest.length">
      <summary>나머지 {{ rest.length }}건 보기</summary>
      <ul class="ids">
        <li v-for="id in rest" :key="id">
          <ExternalLink :href="osvUrl(id)">{{ id }}</ExternalLink>
        </li>
      </ul>
    </details>
  </div>
</template>

<style scoped>
.ids {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 16px;
}

summary {
  padding-block: 11px;
  cursor: pointer;
}
</style>
