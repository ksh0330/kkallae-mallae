<script setup>
import { computed, ref, watch } from 'vue'
import { parseApiError } from '@/api/errors'
import { getDependencyFile, listDependencyFiles, restoreDependencyFile } from '@/api/projects'
import AppDialog from '@/components/AppDialog.vue'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import { showToast } from '@/composables/useToast'
import { fileSource } from './dependencyFile'
import { formatDateTime } from './format'

// 지난 의존성 파일과 되돌리기. 되돌리면 그 내용이 새 파일로 저장되고 지난 기록은 그대로 남는다.
const props = defineProps({
  projectId: { type: String, required: true },
  latest: { type: Object, required: true },
})
const emit = defineEmits(['restored'])

const files = ref([])
const past = computed(() => files.value.filter((file) => !file.is_latest))
const dialog = ref(null)
const picked = ref(null)
// 되돌리면 빠지는 줄과 들어오는 줄. 비교하는 중이면 null
const changes = ref(null)
const isSaving = ref(false)
const message = ref('')
let latestPick = 0

async function load() {
  try {
    files.value = (await listDependencyFiles(props.projectId)).data
  } catch {
    // 지난 목록이 없어도 지금 파일은 볼 수 있다.
    files.value = []
  }
}
watch(() => props.latest.id, load, { immediate: true })

const packageLines = (text) => text.split(/\r?\n/).map((line) => line.trim()).filter((line) => line && !line.startsWith('#'))

async function open(file) {
  const current = ++latestPick
  picked.value = file
  changes.value = null
  message.value = ''
  dialog.value.open()
  try {
    const { data } = await getDependencyFile(props.projectId, file.id)
    if (current !== latestPick) return
    const now = packageLines(props.latest.requirements_txt)
    const then = packageLines(data.requirements_txt)
    changes.value = {
      removed: now.filter((line) => !then.includes(line)),
      added: then.filter((line) => !now.includes(line)),
    }
  } catch (error) {
    if (current === latestPick) message.value = parseApiError(error).message
  }
}

async function restore() {
  isSaving.value = true
  message.value = ''
  try {
    const { data } = await restoreDependencyFile(props.projectId, picked.value.id)
    dialog.value.close()
    showToast('지난 파일로 되돌렸습니다.')
    emit('restored', data)
  } catch (error) {
    message.value = parseApiError(error).message
  } finally {
    isSaving.value = false
  }
}
</script>

<template>
  <details v-if="past.length" class="more">
    <summary>지난 파일 {{ past.length }}개</summary>
    <ul>
      <li v-for="file in past" :key="file.id" class="row">
        <span class="row__text">
          <strong>{{ formatDateTime(file.created_at) }}</strong>
          <span class="small muted">{{ fileSource(file.source).text }}, 패키지 {{ file.package_count }}개</span>
        </span>
        <button class="btn btn--small btn--text" type="button" @click="open(file)">
          <AppIcon name="refresh" :size="16" />되돌리기
        </button>
      </li>
    </ul>
  </details>
  <AppDialog ref="dialog" title="지난 파일로 되돌리기">
    <p v-if="picked">{{ formatDateTime(picked.created_at) }} 파일로 바꾸고 다시 분석합니다.</p>
    <p v-if="!changes && !message" class="waiting" role="status"><span class="spinner" aria-hidden="true" />바뀌는 줄을 확인하는 중</p>
    <template v-else-if="changes">
      <ul v-if="changes.removed.length || changes.added.length" class="diff">
        <li v-for="(line, index) in changes.removed" :key="`old-${index}`" class="diff__old"><span class="sr-only">빠짐: </span><code>− {{ line }}</code></li>
        <li v-for="(line, index) in changes.added" :key="`new-${index}`" class="diff__new"><span class="sr-only">들어옴: </span><code>+ {{ line }}</code></li>
      </ul>
      <p v-else>패키지 목록은 현재 파일과 같습니다.</p>
    </template>
    <ErrorText v-if="message">{{ message }}</ErrorText>
    <div class="actions actions--end">
      <button class="btn" type="button" :disabled="isSaving" @click="dialog.close()">닫기</button>
      <button class="btn btn--main" type="button" :disabled="isSaving || !changes" @click="restore">
        <span v-if="isSaving" class="spinner" aria-hidden="true" />{{ isSaving ? '되돌리는 중' : '되돌리고 다시 분석' }}
      </button>
    </div>
  </AppDialog>
</template>

<style scoped>
.row { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding-block: 8px; border-bottom: 1px solid var(--line); }
.row__text { display: grid; }
.waiting { display: flex; align-items: center; gap: 10px; }
.diff { display: grid; gap: 4px; font-size: var(--fs-small); }
.diff li { padding: 4px 12px; border-radius: var(--radius); overflow-wrap: anywhere; }
.diff__old { background: #ffebe9; }
.diff__new { background: #dafbe1; font-weight: 700; }
</style>
