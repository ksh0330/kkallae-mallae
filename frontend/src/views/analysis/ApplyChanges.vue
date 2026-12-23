<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { isTimeout, parseApiError } from '@/api/errors'
import { runAnalysis, uploadDependencyFile } from '@/api/projects'
import AppDialog from '@/components/AppDialog.vue'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import TaskProgress from '@/components/TaskProgress.vue'
import { showToast } from '@/composables/useToast'
import { DEPENDENCY_FILE, unreadPackages } from '@/views/projects/dependencyFile'
import { CannotApply, checkLatest } from './applyChanges'
import { ANALYSIS_STEPS } from './labels'

// 고른 버전을 새 의존성 파일로 저장하고, 다시 분석해 이전 결과와 비교하는 화면까지 잇는다.
// 이전 파일은 서버에 그대로 남는다.
const props = defineProps({
  run: { type: Object, required: true },
  label: { type: String, required: true },
  // 창 제목. 없으면 버튼 이름을 쓴다.
  title: { type: String, default: '' },
  warning: { type: String, default: '' },
  // 저장할 { content, lines }를 돌려주는 함수
  prepare: { type: Function, required: true },
  main: { type: Boolean, default: false },
})

const router = useRouter()
const dialog = ref(null)
const file = ref(null)
// '', preparing, saving, analysing
const busy = ref('')
const message = ref('')
const isSaved = ref(false)

const describe = (error) => (error instanceof CannotApply ? error.message : parseApiError(error).message)

async function open() {
  message.value = ''
  dialog.value.open()
  if (busy.value || isSaved.value) return
  file.value = null
  busy.value = 'preparing'
  try {
    file.value = await props.prepare()
  } catch (error) {
    message.value = describe(error)
  } finally {
    busy.value = ''
  }
}

async function analyse() {
  busy.value = 'analysing'
  message.value = ''
  const from = router.currentRoute.value.fullPath
  try {
    const { data } = await runAnalysis(props.run.project.id)
    // 기다리는 동안 다른 화면으로 갔으면 끌고 오지 않는다.
    if (router.currentRoute.value.fullPath === from) {
      router.push({ name: 'analysis-detail', params: { analysisId: data.id } })
    }
  } catch (error) {
    message.value = isTimeout(error)
      ? '새 파일은 저장했지만 분석 응답이 늦습니다. 잠시 후 프로젝트에서 결과를 확인하세요.'
      : '새 파일은 저장했지만 분석하지 못했습니다. 분석만 다시 실행하세요.'
  } finally {
    busy.value = ''
  }
}

async function apply() {
  if (busy.value) return
  busy.value = 'saving'
  message.value = ''
  try {
    // 창을 열어 둔 사이 팀원이 파일을 바꿨으면 덮지 않는다.
    await checkLatest(props.run)
    await uploadDependencyFile(
      props.run.project.id,
      new File([file.value.content], DEPENDENCY_FILE.name, { type: 'text/plain' }),
      'version',
    )
  } catch (error) {
    message.value = isTimeout(error)
      ? '저장했는지 확인하지 못했습니다. 프로젝트의 의존성 파일에서 등록 시각을 확인하세요.'
      : describe(error)
    busy.value = ''
    return
  }
  isSaved.value = true
  showToast('새 의존성 파일을 저장했습니다.')
  await analyse()
}
</script>

<template>
  <button class="btn" :class="{ 'btn--main': main }" type="button" @click="open"><AppIcon name="check" />{{ label }}</button>
  <AppDialog ref="dialog" :title="title || label">
    <p v-if="busy === 'preparing'" class="waiting" role="status">
      <span class="spinner" aria-hidden="true" />바뀌는 줄을 확인하는 중…
    </p>
    <template v-else-if="file">
      <div class="stack">
        <p v-if="warning" class="major"><AppIcon name="alert" />{{ warning }}</p>
        <p>아래 {{ file.lines.length }}줄이 바뀐 새 의존성 파일을 저장하고 다시 분석합니다.</p>
        <ul class="lines-list">
          <li v-for="line in file.lines" :key="line.after">
            <code v-if="line.before" class="before"><span class="sr-only">전: </span>{{ line.before }}</code>
            <span v-else class="small muted">새로 추가</span>
            <code class="after"><span class="sr-only">후: </span>{{ line.after }}</code>
          </li>
        </ul>
        <p class="lines small muted">
          <span>이전 파일은 그대로 남습니다. </span>
          <span v-if="unreadPackages(run.source_file).length">{{ run.source_file.format }}에서 읽지 못한 패키지 {{ unreadPackages(run.source_file).length }}개는 새 파일에도 없습니다. 따로 확인하세요. </span>
          <span>코드가 새 버전에서 동작하는지는 테스트로 확인하세요. </span>
        </p>
      </div>
      <TaskProgress :pending="busy === 'analysing'" title="새 파일을 분석하는 중" :steps="ANALYSIS_STEPS" />
    </template>
    <ErrorText v-if="message && !busy"><SentenceLines :text="message" /></ErrorText>
    <div v-if="busy !== 'preparing'" class="actions actions--end">
      <button class="btn" type="button" :disabled="busy === 'saving'" @click="dialog.close()">닫기</button>
      <button v-if="isSaved" class="btn btn--main" type="button" :disabled="Boolean(busy)" @click="analyse">
        <span v-if="busy" class="spinner" aria-hidden="true" /><AppIcon v-else name="refresh" />{{ busy ? '분석하는 중' : '분석 다시 실행' }}
      </button>
      <button v-else-if="file" class="btn btn--main" type="button" :disabled="Boolean(busy)" @click="apply">
        <span v-if="busy" class="spinner" aria-hidden="true" />{{ busy ? '저장하는 중' : '저장하고 다시 분석' }}
      </button>
    </div>
  </AppDialog>
</template>

<style scoped>
.waiting { display: flex; align-items: center; gap: 10px; }
.major { display: flex; gap: 8px; font-weight: 700; color: var(--review); }
.lines-list { display: grid; gap: 8px; font-size: var(--fs-small); }
.lines-list li { display: grid; overflow: hidden; border: 1px solid var(--line); border-radius: var(--radius); }
.lines-list li > .small { padding: 4px 12px; }
.lines-list code { padding: 4px 12px; overflow-wrap: anywhere; }
.before { background: #ffebe9; }
.before::before { content: '− '; }
.after { background: #dafbe1; font-weight: 700; }
.after::before { content: '+ '; }
</style>
