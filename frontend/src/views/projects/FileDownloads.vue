<script setup>
import { computed, ref } from 'vue'
import { getAnalysis, getAnalysisReport, getBaseline } from '@/api/projects'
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
  // 창 안에서 분석을 시작할 수 있는 화면인지
  canAnalyse: { type: Boolean, default: false },
})
const emit = defineEmits(['analyse'])

const dialog = ref(null)
const files = ref([])
const isLoading = ref(false)
// 서버가 지금 파일을 보고 알려 주는 주의할 점
const warnings = ref([])
const VISIBLE_WARNINGS = 3
// Dockerfile처럼 requirements로 바꿔 읽은 파일. 그 파일 자체는 고쳐 드리지 않는다.
const source = ref({ converted: [], count: 1, edits: [] })
let latest = 0

const needsAnalysis = computed(() => props.canAnalyse && warnings.value.some(({ code }) => code === 'NOT_ANALYSED'))
function analyse() {
  dialog.value.close()
  emit('analyse')
}
const ready = computed(() => files.value.filter((file) => file.content !== null))
const baseName = computed(() => props.projectName.trim().replace(/[\\/:*?"<>|\s]+/g, '-'))

const file = (key, name, hint, content, reason = '') => ({ key, name, hint, content, reason })
const NO_RUN = '분석한 뒤에 받을 수 있습니다.'
const FAILED = '지금은 만들 수 없습니다. 창을 닫고 다시 열어 주세요.'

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
    const content = source.value.content
    if (content) return file('fixed', 'requirements.txt', hint, content)
  } catch {
    // 아래에서 만들지 못했다고 알린다.
  }
  return file('fixed', 'requirements.txt', hint, null, FAILED)
}

async function readSource() {
  try {
    const { data } = await getBaseline(props.projectId, 'requirements')
    source.value = {
      content: data.content, converted: data.converted ?? [], count: data.file_count ?? 1, edits: data.edits ?? [],
    }
  } catch {
    source.value = { converted: [], count: 1, edits: [] }
  }
}

// 지금 파일을 그대로 내주는지, 여러 파일이나 다른 형식에서 읽어 만든 것인지 밝힌다.
function currentHint(fallback) {
  const { converted, count } = source.value
  if (count > 1) return `파일 ${count}개의 패키지를 합친 내용입니다.`
  return converted.length ? `${converted[0]}에서 읽은 패키지 목록입니다.` : fallback
}

async function analysisFiles() {
  await readSource()
  const reportHint = '분석 결과 보고서'
  const fixedHint = '추천한 방법으로 버전을 변경한 파일'
  const reportName = (date) => `kkallae-${baseName.value}-${date}.md`
  if (!props.runId) {
    return [
      file('report', '분석 보고서', reportHint, null, NO_RUN),
      await currentFile(currentHint('현재 사용 중인 파일')),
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
      : await currentFile(currentHint(run ? '변경할 버전이 없어 현재 파일과 같습니다.' : '현재 사용 중인 파일')),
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
    <div v-if="!isLoading && needsAnalysis">
      <button class="btn btn--small" type="button" @click="analyse"><AppIcon name="search" :size="16" />분석 시작</button>
    </div>
    <div v-if="!isLoading && source.converted.length" class="small">
      <p><strong>{{ source.converted.join(', ') }}</strong> 파일은 직접 수정해야 합니다.</p>
      <ul v-if="source.edits.length" class="edits">
        <li v-for="(edit, index) in source.edits" :key="index">
          {{ edit.file }}: <code v-if="edit.before">{{ edit.before }}</code><span v-else>새로 추가</span> → <code>{{ edit.after }}</code>
        </li>
      </ul>
    </div>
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
