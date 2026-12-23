<script setup>
import { computed, onMounted, ref } from 'vue'
import { createExplanation, getSavedExplanation, isExplanationEnabled, refreshAiUsage } from '@/api/ai'
import { useKept } from '@/composables/useKept'
import { useSubmit } from '@/composables/useSubmit'
import { PLATFORM } from '@/views/analysis/labels'
import AiQuota from '@/components/AiQuota.vue'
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

const SEVERITY = {
  CRITICAL: { text: '매우 심각', tone: 'block', icon: 'alert' },
  HIGH: { text: '높음', tone: 'block', icon: 'alert' },
  MODERATE: { text: '보통', tone: 'review', icon: 'alert' },
  LOW: { text: '낮음', tone: 'unknown', icon: 'info' },
}
const UNKNOWN_SEVERITY = { text: '미확인', tone: 'unknown', icon: 'info' }

const isEnabled = ref(false)
const isReady = ref(false)
const explanation = useKept(`explain:${props.target}:${props.targetId}`, null)
// 정해진 형식의 답에만 표가 있다. 예전에 저장했거나 형식이 틀린 답은 글로 보여준다.
const hasFormat = computed(() => Array.isArray(explanation.value?.packages))
const hidden = computed(() => (explanation.value.package_count ?? 0) - explanation.value.packages.length)

const { isPending, message, submit } = useSubmit(async () => {
  try {
    explanation.value = (await createExplanation(props.target, props.targetId)).data
  } finally {
    // 남은 횟수를 바로 바꾼다.
    refreshAiUsage()
  }
})

const platforms = (environments) =>
  [...new Set(environments.map(({ platform }) => PLATFORM[platform] || platform))].join(', ')

// 같은 패키지의 취약점은 한 표에 모은다. 순서(심각한 것부터)는 서버가 정한 대로 둔다.
const groups = computed(() => {
  const found = new Map()
  for (const item of explanation.value?.vulnerabilities ?? []) {
    const key = `${item.package}:${item.existing}`
    if (!found.has(key)) found.set(key, { key, name: item.package, existing: item.existing, items: [] })
    found.get(key).items.push(item)
  }
  return [...found.values()]
})
// 취약점은 표가 보여 주므로, 표가 있으면 같은 말을 하는 주의할 점은 뺀다.
const cautions = computed(() =>
  explanation.value.cautions.filter((text) => !groups.value.length || !text.includes('취약점')),
)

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
        <span v-if="isPending" class="spinner" aria-hidden="true" /><AppIcon v-else name="spark" />{{ isPending ? '설명을 만드는 중' : 'AI 쉬운 설명' }}
      </button>
    </p>
    <AiQuota v-if="!explanation" :refresh-key="isPending" />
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

        <section v-if="groups.length" class="part">
          <h3 class="part__title">{{ explanation.more_vulnerabilities ? `심각한 순서로 ${explanation.vulnerabilities.length}개` : '취약점' }}</h3>
          <div v-for="group in groups" :key="group.key" class="group">
            <p class="group__head">
              <strong>{{ group.name }}</strong>
              <span v-if="!explanation.more_vulnerabilities" class="info-tag">{{ group.items.length }}개</span>
              <span v-if="group.existing" class="info-tag">요청 전부터 있음</span>
            </p>
            <table class="table table--cards vulns">
              <thead>
                <tr>
                  <th scope="col" class="col-level">심각도</th><th scope="col">문제</th><th scope="col">조건</th>
                  <th scope="col">영향</th><th scope="col" class="col-fix">수정된 버전</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="item in group.items" :key="item.ids.join()">
                  <td data-label="심각도">
                    <span class="level" :class="`v-${(SEVERITY[item.severity] ?? UNKNOWN_SEVERITY).tone}`">
                      <AppIcon :name="(SEVERITY[item.severity] ?? UNKNOWN_SEVERITY).icon" :size="16" />{{ (SEVERITY[item.severity] ?? UNKNOWN_SEVERITY).text }}
                    </span>
                  </td>
                  <td data-label="문제">
                    <div>
                      {{ item.problem }}
                      <details class="more small">
                        <summary>원문</summary>
                        <p class="ids">
                          <ExternalLink v-for="id in item.ids" :key="id" :href="`https://osv.dev/vulnerability/${encodeURIComponent(id)}`">{{ id }}</ExternalLink>
                        </p>
                      </details>
                    </div>
                  </td>
                  <td data-label="조건">{{ item.when || '-' }}</td>
                  <td data-label="영향">{{ item.impact || '-' }}</td>
                  <td data-label="수정된 버전">{{ item.fixed_versions.join(', ') || '아직 없음' }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <p v-if="explanation.more_vulnerabilities" class="small muted">나머지 {{ explanation.more_vulnerabilities }}개를 포함한 전체는 패키지별 결과에 있습니다.</p>
        </section>

        <section v-if="explanation.packages.length" class="part">
          <h3 class="part__title">변경할 패키지</h3>
          <table class="table table--cards changes">
            <thead>
              <tr><th scope="col">패키지</th><th scope="col">현재 버전</th><th scope="col">변경할 버전</th><th scope="col" class="why">이유</th></tr>
            </thead>
            <tbody>
              <tr v-for="(item, index) in explanation.packages" :key="index">
                <td data-label="패키지">
                  <span><strong>{{ item.name }}</strong><span v-if="item.environments?.length" class="small muted where">{{ platforms(item.environments) }}</span></span>
                </td>
                <td data-label="현재 버전">{{ item.from || '-' }}</td>
                <td data-label="변경할 버전"><strong>{{ item.to || '-' }}</strong></td>
                <td data-label="이유">{{ item.reason }}</td>
              </tr>
            </tbody>
          </table>
          <p v-if="hidden > 0" class="small muted">이 밖에 {{ hidden }}개가 더 변경됩니다.</p>
        </section>

        <ul v-if="cautions.length" class="rows" aria-label="주의할 점">
          <li v-for="(caution, index) in cautions" :key="index" class="row row--warn">
            <AppIcon name="alert" :size="18" /><span>{{ caution }}</span>
          </li>
        </ul>

        <section v-if="explanation.next_steps.length" class="part">
          <h3 class="part__title">지금 할 일</h3>
          <ul class="rows">
            <li v-for="(step, index) in explanation.next_steps" :key="index" class="row">
              <AppIcon name="chevron-right" :size="18" /><span>{{ step }}</span>
            </li>
          </ul>
        </section>
        <p v-if="isEnabled && explanation.is_old_format && !isPending">
          <button class="btn btn--text" type="button" @click="submit()"><AppIcon name="refresh" />취약점 설명까지 다시 만들기</button>
        </p>
      </div>

      <div v-else-if="explanation" class="panel stack plain">
        <p><SentenceLines :text="explanation.summary" /></p>
        <ul v-if="explanation.points.length" class="rows">
          <li v-for="(point, index) in explanation.points" :key="index" class="row row--warn"><AppIcon name="info" :size="18" /><span><SentenceLines :text="point" /></span></li>
        </ul>
        <template v-if="explanation.next_steps.length">
          <p><strong>확인할 일</strong></p>
          <ul class="rows">
            <li v-for="(step, index) in explanation.next_steps" :key="index" class="row"><AppIcon name="chevron-right" :size="18" /><span><SentenceLines :text="step" /></span></li>
          </ul>
        </template>
        <p v-if="isEnabled && explanation.is_old_format && !isPending">
          <button class="btn btn--text" type="button" @click="submit()"><AppIcon name="refresh" />새 형식으로 다시 만들기</button>
        </p>
      </div>
    </div>
  </section>
</template>

<style scoped>
.answer { display: grid; gap: 24px; min-width: 0; }
.group { display: grid; gap: 4px; min-width: 0; }
.group__head { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 12px; }
.vulns { table-layout: fixed; }
.vulns td { overflow-wrap: anywhere; }
.col-level { width: 7.5em; }
.col-fix { width: 7em; }
.level {
  display: inline-flex; align-items: center; gap: 4px; justify-self: start; padding: 2px 8px; border-radius: 6px;
  background: var(--v-bg); color: var(--v); font-size: var(--fs-small); font-weight: 700; white-space: nowrap;
}
.ids { display: flex; flex-wrap: wrap; gap: 4px 12px; }
.conclusion { max-width: 40em; margin: 0; font-size: var(--fs-lead); font-weight: 700; line-height: 1.5; }
.part { display: grid; gap: 8px; min-width: 0; }
.part__title { margin: 0; font-size: var(--fs-lead); font-weight: 700; }
.changes .why { width: 46%; }
.changes td { overflow-wrap: anywhere; }
.where { display: block; }
.plain > *, .rows { max-width: 44em; }
.rows { display: grid; gap: 6px; margin: 0; padding: 0; list-style: none; }
.row { display: grid; grid-template-columns: 18px minmax(0, 1fr); gap: 10px; align-items: start; }
.row .app-icon { margin-top: 3px; color: var(--brand); }
.row--warn { padding: 8px 12px; border-radius: 8px; background: var(--review-bg); }
.row--warn .app-icon { color: var(--review); }
</style>
