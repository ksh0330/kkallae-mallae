<script setup>
import { onMounted, ref } from 'vue'
import { createExplanation, isExplanationEnabled, refreshAiUsage } from '@/api/ai'
import { useKept } from '@/composables/useKept'
import { useSubmit } from '@/composables/useSubmit'
import AiUse from '@/views/analysis/AiUse.vue'
import AppIcon from './AppIcon.vue'
import SentenceLines from './SentenceLines.vue'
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
  try {
    explanation.value = (await createExplanation(props.target, props.targetId)).data
  } finally {
    // 상단의 남은 횟수를 바로 바꾼다.
    refreshAiUsage()
  }
})

onMounted(async () => {
  isEnabled.value = await isExplanationEnabled()
})
</script>

<template>
  <section v-if="isEnabled" class="stack" aria-label="AI 설명">
    <p v-if="!explanation">
      <button class="btn" type="button" :disabled="isPending" @click="submit()">
        <span v-if="isPending" class="spinner" aria-hidden="true" /><AppIcon v-else name="spark" />{{ isPending ? '설명을 만드는 중' : 'AI 쉬운 설명' }}<AiUse v-if="!isPending" />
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
      <div v-if="explanation" class="panel stack answer">
        <p class="small muted">AI가 쓴 설명이라 틀릴 수 있습니다. 결정은 판정과 이유로 하세요.</p>
        <p><SentenceLines :text="explanation.summary" /></p>
        <ul v-if="explanation.points.length" class="list">
          <li v-for="(point, index) in explanation.points" :key="index"><SentenceLines :text="point" /></li>
        </ul>
        <template v-if="explanation.next_steps.length">
          <p><strong>확인할 일</strong></p>
          <ul class="list">
            <li v-for="(step, index) in explanation.next_steps" :key="index"><SentenceLines :text="step" /></li>
          </ul>
        </template>
      </div>
    </div>
  </section>
</template>

<style scoped>
.answer > * {
  max-width: 44em;
}

.list {
  padding-left: 1.2em;
  list-style: disc;
}
</style>
