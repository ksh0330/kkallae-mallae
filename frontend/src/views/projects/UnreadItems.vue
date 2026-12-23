<script setup>
import { computed } from 'vue'
import SentenceLines from '@/components/SentenceLines.vue'

// 올린 파일에서 분석에 넣지 못한 항목과 이유. 패키지는 펼쳐 보여주고, 개발용 묶음처럼 기본 설치에 없는 항목은 접는다.
const props = defineProps({
  unread: { type: Array, required: true },
})

const VISIBLE = 5

const packages = computed(() => props.unread.filter((entry) => entry.is_package))
const lists = computed(() =>
  [
    { key: 'shown', entries: packages.value.slice(0, VISIBLE) },
    { key: 'more', entries: packages.value.slice(VISIBLE), summary: '나머지' },
    { key: 'others', entries: props.unread.filter((entry) => !entry.is_package), summary: '그 밖에 알아둘 항목' },
  ].filter(({ entries }) => entries.length),
)
</script>

<template>
  <component :is="list.summary ? 'details' : 'div'" v-for="list in lists" :key="list.key" :class="{ more: list.summary }">
    <summary v-if="list.summary">{{ list.summary }} {{ list.entries.length }}개 보기</summary>
    <ul>
      <li v-for="(entry, index) in list.entries" :key="index" class="reason">
        <p class="line">
          <strong>{{ entry.text }}</strong>
          <span v-if="entry.line_number" class="small muted">올린 파일 {{ entry.line_number }}번째 줄</span>
        </p>
        <p class="small"><SentenceLines :text="entry.reason" /></p>
      </li>
    </ul>
  </component>
</template>

<style scoped>
.line { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 12px; overflow-wrap: anywhere; }
</style>
