<script setup>
import { computed, onMounted, ref } from 'vue'
import { createExplanation, getSavedExplanation, isExplanationEnabled, refreshAiUsage } from '@/api/ai'
import { useKept } from '@/composables/useKept'
import { useSubmit } from '@/composables/useSubmit'
import AiUse from '@/views/analysis/AiUse.vue'
import { PLATFORM } from '@/views/analysis/labels'
import AppIcon from './AppIcon.vue'
import ExternalLink from './ExternalLink.vue'
import SentenceLines from './SentenceLines.vue'
import TaskProgress from './TaskProgress.vue'

// 저장된 판정을 AI가 쉽게 풀어 쓴 글. 이미 만든 설명은 바로 보여주고, 없을 때만 만드는 버튼을 둔다.
// 같은 자리에서 대상이 바뀌는 화면은 :key에 대상 id를 주어 이전 설명이 남지 않게 한다.
const props = defineProps({
  // 'analysis' 또는 'package_request'
  target: { type: String, required: true },
  targetId: { type: Number, required: true },
})

const SEVERITY_TEXT = { CRITICAL: '매우 심각', HIGH: '심각도 높음', MODERATE: '심각도 보통', LOW: '심각도 낮음' }

const isEnabled = ref(false)
const isReady = ref(false)
const explanation = useKept(`explain:${props.target}:${props.targetId}`, null)
// 체크한 할 일. 새로고침하면 처음으로 돌아간다.
const done = useKept(`explain-done:${props.target}:${props.targetId}`, [])
// 정해진 형식의 답에만 표가 있다. 예전에 저장했거나 형식이 틀린 답은 글로 보여준다.
const hasFormat = computed(() => Array.isArray(explanation.value?.packages))
const hidden = computed(() => (explanation.value.package_count ?? 0) - explanation.value.packages.length)

const { isPending, message, submit } = useSubmit(async () => {
  try {
    explanation.value = (await createExplanation(props.target, props.targetId)).data
    done.value = []
  } finally {
    // 상단의 남은 횟수를 바로 바꾼다.
    refreshAiUsage()
  }
})

const platforms = (environments) =>
  [...new Set(environments.map(({ platform }) => PLATFORM[platform] || platform))].join(', ')

function toggle(index) {
  done.value = done.value.includes(index) ? done.value.filter((item) => item !== index) : [...done.value, index]
}

onMounted(async () => {
  const [enabled, saved] = await Promise.all([
    isExplanationEnabled(),
    // 찾지 못해도 새로 만들 수 있으므로 오류를 보이지 않는다.
    explanation.value ? null : getSavedExplanation(props.target, props.targetId).catch(() => null),
  ])
  isEnabled.value = enabled
  if (saved) explanation.value ??= saved
  isReady.value = true
})
</script>

<template>
  <section v-if="isReady && (isEnabled || explanation)" class="stack" aria-label="AI 설명">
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
      <div v-if="explanation && hasFormat" class="answer">
        <p class="conclusion"><SentenceLines :text="explanation.conclusion" /></p>

        <section v-if="explanation.vulnerabilities?.length" class="part">
          <h3 class="part__title">어떤 취약점인가요</h3>
          <ul class="vulns">
            <li v-for="item in explanation.vulnerabilities" :key="item.ids.join()" class="vuln">
              <p class="vuln__head">
                <strong>{{ item.package }}</strong>
                <span class="info-tag">{{ SEVERITY_TEXT[item.severity] ?? '심각도 미확인' }}</span>
                <span v-if="item.existing" class="info-tag">요청 전부터 있던 것</span>
              </p>
              <p><SentenceLines :text="item.problem" /></p>
              <dl class="facts small">
                <template v-if="item.when"><dt>언제 위험해요</dt><dd>{{ item.when }}</dd></template>
                <template v-if="item.impact"><dt>생길 수 있는 일</dt><dd>{{ item.impact }}</dd></template>
                <dt>고친 버전</dt>
                <dd>{{ item.fixed_versions.length ? item.fixed_versions.join(', ') : '등록된 고친 버전이 없어요' }}</dd>
              </dl>
              <details class="more small">
                <summary>번호와 원문</summary>
                <p class="vuln__ids">
                  <ExternalLink v-for="id in item.ids" :key="id" :href="`https://osv.dev/vulnerability/${encodeURIComponent(id)}`">{{ id }}</ExternalLink>
                </p>
              </details>
            </li>
          </ul>
          <p v-if="explanation.more_vulnerabilities" class="small muted">덜 심각한 {{ explanation.more_vulnerabilities }}개는 패키지별 결과에서 볼 수 있어요.</p>
        </section>

        <section v-if="explanation.packages.length" class="part">
          <h3 class="part__title">바꿀 패키지</h3>
          <table class="table table--cards changes">
            <thead>
              <tr><th scope="col">패키지</th><th scope="col">지금 버전</th><th scope="col">바꿀 버전</th><th scope="col" class="why">이유</th></tr>
            </thead>
            <tbody>
              <tr v-for="(item, index) in explanation.packages" :key="index">
                <td data-label="패키지">
                  <span><strong>{{ item.name }}</strong><span v-if="item.environments?.length" class="small muted where">{{ platforms(item.environments) }}</span></span>
                </td>
                <td data-label="지금 버전">{{ item.from || '-' }}</td>
                <td data-label="바꿀 버전"><strong>{{ item.to || '-' }}</strong></td>
                <td data-label="이유">{{ item.reason }}</td>
              </tr>
            </tbody>
          </table>
          <p v-if="hidden > 0" class="small muted">이 밖에 {{ hidden }}개가 더 바뀝니다.</p>
        </section>

        <section v-if="explanation.cautions.length" class="part">
          <h3 class="part__title">주의할 점</h3>
          <ul class="list">
            <li v-for="(caution, index) in explanation.cautions" :key="index">{{ caution }}</li>
          </ul>
        </section>

        <section class="part">
          <h3 class="part__title">지금 할 일</h3>
          <ul class="todos">
            <li v-for="(step, index) in explanation.next_steps" :key="index">
              <button type="button" class="todo" role="checkbox" :aria-checked="done.includes(index)" @click="toggle(index)">
                <span class="todo__box" aria-hidden="true"><AppIcon v-if="done.includes(index)" name="check" :size="16" /></span>
                <span class="todo__text">{{ step }}</span>
              </button>
            </li>
          </ul>
        </section>
        <p class="small muted">AI가 쓴 설명이라 틀릴 수 있습니다.</p>
        <p v-if="isEnabled && explanation.is_old_format && !isPending">
          <button class="btn btn--text" type="button" @click="submit()"><AppIcon name="refresh" />취약점 설명까지 다시 만들기<AiUse /></button>
        </p>
      </div>

      <div v-else-if="explanation" class="panel stack plain">
        <p class="small muted">AI가 쓴 설명이라 틀릴 수 있습니다.</p>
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
        <p v-if="isEnabled && explanation.is_old_format && !isPending">
          <button class="btn btn--text" type="button" @click="submit()"><AppIcon name="refresh" />새 형식으로 다시 만들기<AiUse /></button>
        </p>
      </div>
    </div>
  </section>
</template>

<style scoped>
.answer { display: grid; gap: 24px; min-width: 0; }
.vulns { display: grid; gap: 16px; max-width: 44em; margin: 0; padding: 0; list-style: none; }
.vuln { display: grid; gap: 6px; padding-left: 12px; border-left: 3px solid var(--brand); overflow-wrap: anywhere; }
.vuln__head { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 12px; }
.vuln__ids { display: flex; flex-wrap: wrap; gap: 4px 16px; }
.conclusion { max-width: 34em; margin: 0; font-size: var(--fs-key); font-weight: 700; line-height: 1.45; }
.part { display: grid; gap: 8px; min-width: 0; }
.part__title { margin: 0; font-size: var(--fs-lead); font-weight: 700; }
.changes .why { width: 46%; }
.changes td { overflow-wrap: anywhere; }
.where { display: block; }
.plain > *, .list, .todos { max-width: 44em; }
.list { margin: 0; padding-left: 1.2em; list-style: disc; }
.list li + li { margin-top: 4px; }
.todos { margin: 0; padding: 0; list-style: none; }
.todo {
  display: grid; grid-template-columns: 24px minmax(0, 1fr); gap: 12px; align-items: start;
  width: 100%; min-height: 44px; padding: 10px 0; border: 0; background: none; color: inherit; font: inherit; text-align: left; cursor: pointer;
}
.todo__box {
  display: grid; place-items: center; width: 24px; height: 24px; border: 2px solid var(--line-strong); border-radius: 6px; color: var(--on-brand);
}
.todo[aria-checked="true"] .todo__box { border-color: var(--brand); background: var(--brand); }
.todo[aria-checked="true"] .todo__text { color: var(--ink-2); text-decoration: line-through; }
</style>
