<script setup>
import { computed } from 'vue'
import SentenceLines from '@/components/SentenceLines.vue'

// 올린 파일에서 분석에 넣지 못한 항목. 같은 이유끼리 묶고, 개발용 묶음처럼 기본 설치에 없는 항목은 접는다.
const props = defineProps({
  unread: { type: Array, required: true },
})

function groupByReason(entries) {
  const groups = new Map()
  for (const entry of entries) groups.set(entry.reason, [...(groups.get(entry.reason) ?? []), entry])
  return [...groups].map(([reason, items]) => ({ reason, items }))
}

const lists = computed(() =>
  [true, false]
    .map((isPackage) => props.unread.filter((entry) => entry.is_package === isPackage))
    .map((entries, index) => ({ folded: index === 1, count: entries.length, groups: groupByReason(entries) }))
    .filter(({ count }) => count),
)
</script>

<template>
  <component :is="list.folded ? 'details' : 'div'" v-for="list in lists" :key="String(list.folded)" :class="{ more: list.folded }">
    <summary v-if="list.folded">그 밖에 알아둘 항목 {{ list.count }}개 보기</summary>
    <div v-for="group in list.groups" :key="group.reason" class="reason">
      <p><SentenceLines :text="group.reason" /></p>
      <ul class="info-tags">
        <li v-for="(entry, index) in group.items" :key="index" class="info-tag item">
          {{ entry.text }}<span v-if="entry.line_number" class="muted">{{ entry.line_number }}번째 줄</span>
        </li>
      </ul>
    </div>
  </component>
</template>

<style scoped>
.item { gap: 8px; overflow-wrap: anywhere; }
</style>
