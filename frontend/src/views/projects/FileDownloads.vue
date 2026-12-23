<script setup>
import { computed, ref } from 'vue'
import { getAnalysis, getAnalysisReport, getBaseline, getProject } from '@/api/projects'
import AppDialog from '@/components/AppDialog.vue'
import AppIcon from '@/components/AppIcon.vue'
import { saveFile } from '@/composables/saveFile'
import { zip } from './zip'

// 프로젝트에서 받을 수 있는 파일을 한곳에 모은다. 하나씩 또는 zip 하나로 받는다.
const props = defineProps({
  projectId: { type: [String, Number], required: true },
  projectName: { type: String, required: true },
  // 보고서와 고친 파일을 만들 분석. 없으면 그 두 파일은 받을 수 없다.
  runId: { type: Number, default: null },
  // 버튼 옆에 알릴 말. 없으면 빈 문자열
  warning: { type: String, default: '' },
})

const dialog = ref(null)
const files = ref([])
const isLoading = ref(false)
// 서버가 지금 파일을 보고 알려 주는 주의할 점
const warnings = ref([])
const VISIBLE_WARNINGS = 3
let latest = 0

const ready = computed(() => files.value.filter((file) => file.content !== null))
const baseName = computed(() => props.projectName.trim().replace(/[\\/:*?"<>|\s]+/g, '-'))

const file = (key, name, hint, content, reason = '') => ({ key, name, hint, content, reason })
const NO_RUN = '분석한 뒤에 받을 수 있어요.'
const FAILED = '지금은 만들지 못했어요. 창을 닫고 다시 열어 주세요.'

async function baseline(type, name, hint) {
  try {
    const { data } = await getBaseline(props.projectId, type)
    warnings.value = data.warnings ?? []
    return file(type, data.filename || name, hint, data.content)
  } catch {
    return file(type, name, hint, null, FAILED)
  }
}

// 분석 전이거나 바꿀 버전이 없어도 지금 파일은 받을 수 있다.
async function currentFile(hint) {
  try {
    const { data } = await getProject(props.projectId)
    const content = data.latest_dependency_file?.requirements_txt
    if (content) return file('fixed', 'requirements.txt', hint, content)
  } catch {
    // 아래에서 만들지 못했다고 알린다.
  }
  return file('fixed', 'requirements.txt', hint, null, FAILED)
}

async function analysisFiles() {
  const reportHint = '분석 결과 보고서'
  const fixedHint = '추천한 방법으로 버전을 고친 파일'
  const reportName = (date) => `kkallae-${baseName.value}-${date}.md`
  if (!props.runId) {
    return [
      file('report', '분석 보고서', reportHint, null, NO_RUN),
      await currentFile('지금 쓰는 파일'),
    ]
  }
  const [detail, report] = await Promise.allSettled([getAnalysis(props.runId), getAnalysisReport(props.runId)])
  const run = detail.value?.data
  const date = (run?.completed_at ?? run?.created_at ?? new Date().toISOString()).slice(0, 10)
  const plans = run?.plan_files ?? []
  const plan = plans.find(({ strategy }) => strategy === run?.recommendation?.strategy) ?? plans.at(-1)
  const fixed = run?.plans.some(({ changes }) => changes.length) ? plan?.requirements_txt : null
  return [
    report.value
      ? file('report', reportName(date), reportHint, report.value.data)
      : file('report', '분석 보고서', reportHint, null, FAILED),
    fixed
      ? file('fixed', 'requirements.txt', fixedHint, fixed)
      : await currentFile(run ? '바꿀 버전이 없어 지금 파일 그대로예요.' : '지금 쓰는 파일'),
  ]
}

async function open() {
  const current = ++latest
  files.value = []
  warnings.value = []
  isLoading.value = true
  dialog.value.open()
  const [fromRun, constraints, agents] = await Promise.all([
    analysisFiles(),
    baseline('constraints', 'constraints.txt', 'pip install -r requirements.txt -c constraints.txt'),
    baseline('agents', 'AGENTS.md', 'AI 코딩 도구용 버전 기준. AGENTS.md에 붙여 넣으세요.'),
  ])
  if (current !== latest) return
  files.value = [...fromRun, constraints, agents]
  isLoading.value = false
}

const save = ({ name, content }) => saveFile(content, name)

async function saveAll() {
  const entries = await Promise.all(ready.value.map(async ({ name, content }) => (
    { name, bytes: new Uint8Array(await new Blob([content]).arrayBuffer()) }
  )))
  saveFile(zip(entries), `${baseName.value}-파일.zip`, 'application/zip')
}
</script>

<template>
  <button class="btn" type="button" @click="open"><AppIcon name="download" />파일 받기</button>
  <AppDialog ref="dialog" title="파일 받기">
    <p v-if="warning" class="warn"><AppIcon name="alert" />{{ warning }}</p>
    <template v-if="!isLoading && warnings.length">
      <ul class="warnings">
        <li v-for="(item, index) in warnings.slice(0, VISIBLE_WARNINGS)" :key="index" class="warn"><AppIcon name="alert" />{{ item.message }}</li>
      </ul>
      <details v-if="warnings.length > VISIBLE_WARNINGS" class="more small">
        <summary>주의할 점 {{ warnings.length - VISIBLE_WARNINGS }}개 더 보기</summary>
        <ul class="warnings">
          <li v-for="(item, index) in warnings.slice(VISIBLE_WARNINGS)" :key="index">{{ item.message }}</li>
        </ul>
      </details>
    </template>
    <p v-if="isLoading" class="waiting" role="status"><span class="spinner" aria-hidden="true" />파일을 만드는 중</p>
    <ul v-else class="files">
      <li v-for="item in files" :key="item.key">
        <span class="files__text">
          <strong>{{ item.name }}</strong>
          <span class="small muted">{{ item.reason || item.hint }}</span>
        </span>
        <button
          class="btn btn--icon btn--text"
          type="button"
          :disabled="item.content === null"
          :aria-label="`${item.name} 받기`"
          title="받기"
          @click="save(item)"
        >
          <AppIcon name="download" />
        </button>
      </li>
    </ul>
    <div class="actions actions--end">
      <button class="btn" type="button" @click="dialog.close()">닫기</button>
      <button class="btn btn--main" type="button" :disabled="isLoading || !ready.length" @click="saveAll">
        <AppIcon name="download" />모두 받기
      </button>
    </div>
  </AppDialog>
</template>

<style scoped>
.warn { display: flex; align-items: flex-start; gap: 8px; color: var(--review); font-weight: 600; }
.warn .app-icon { flex: none; margin-top: 4px; }
.warnings { display: grid; gap: 6px; }
.waiting { display: flex; align-items: center; gap: 10px; }
.files li { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding-block: 10px; border-bottom: 1px solid var(--line); }
.files__text { display: grid; min-width: 0; overflow-wrap: anywhere; }
</style>
