<script setup>
import { onMounted, ref } from 'vue'
import { createExplanation, isExplanationEnabled } from '@/api/ai'
import { useKept } from '@/composables/useKept'
import { useSubmit } from '@/composables/useSubmit'
import AppIcon from './AppIcon.vue'
import TaskProgress from './TaskProgress.vue'

// 저장된 판정을 AI가 쉽게 풀어 쓴 글. 서버에서 기능을 켜지 않으면 아무것도 보이지 않는다.
// 같은 자리에서 대상이 바뀌는 화면은 :key에 대상 id를 주어 이전 설명이 남지 않게 한다.
const props = defineProps({
  // 'analysis' 또는 'package_request'
  target: { type: String, required: true },
  targetId: { type: Number, required: true },
})

const isEnabled = ref(false)
const explanation = useKept(`explain:${props.target}:${props.targetId}`, null)
const { isPending, message, submit } = useSubmit(async () => {
  const { data } = await createExplanation(props.target, props.targetId)
  explanation.value = data
})

onMounted(async () => {
  isEnabled.value = await isExplanationEnabled()
})
</script>

<template>
  <section v-if="isEnabled" class="stack" aria-label="AI 설명">
    <p v-if="!explanation">
      <button class="btn" type="button" :disabled="isPending" @click="submit()">
        <span v-if="isPending" class="spinner" aria-hidden="true" /><AppIcon v-else name="spark" />{{ isPending ? '설명을 만드는 중' : 'AI 쉬운 설명' }}
      </button>
    </p>
    <TaskProgress
      :pending="isPending"
      title="AI가 설명을 쓰는 중"
      :steps="['저장된 판정과 이유 읽기', '쉬운 말로 풀어 쓰기']"
      :error="message"
      @retry="submit()"
    />
    <div role="status">
      <div v-if="explanation" class="panel stack">
        <p class="lines small muted">
          <span>AI가 쓴 설명입니다. </span>
          <span>판정 근거가 아니며 틀릴 수 있습니다. </span>
          <span>결정할 때는 판정과 이유를 확인하세요. </span>
        </p>
        <p>{{ explanation.summary }}</p>
        <ul v-if="explanation.points.length" class="list">
          <li v-for="(point, index) in explanation.points" :key="index">{{ point }}</li>
        </ul>
        <template v-if="explanation.next_steps.length">
          <p><strong>확인할 일</strong></p>
          <ul class="list">
            <li v-for="(step, index) in explanation.next_steps" :key="index">{{ step }}</li>
          </ul>
        </template>
      </div>
    </div>
  </section>
</template>

<style scoped>
.list {
  padding-left: 1.2em;
  list-style: disc;
}
</style>
