<script setup>
import { computed, ref, watch } from 'vue'
import { removeDependencyFile, uploadDependencyFile } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import CodeBlock from '@/components/CodeBlock.vue'
import ErrorText from '@/components/ErrorText.vue'
import FileDropZone from '@/components/FileDropZone.vue'
import { useSubmit } from '@/composables/useSubmit'
import { FILE_GROUPS, FILE_HINT, fileSource, findFileProblem, unreadPackages } from './dependencyFile'
import FileHistory from './FileHistory.vue'
import PackagePicker from './PackagePicker.vue'
import { formatDateTime } from './format'
import UnreadItems from './UnreadItems.vue'

const props = defineProps({
  projectId: { type: String, required: true },
  latest: { type: Object, default: null },
  // 분석에 쓰는 프로젝트의 Python 버전
  pythonVersion: { type: String, required: true },
  // 지금 함께 분석하는 파일
  files: { type: Array, default: () => [] },
})
const emit = defineEmits(['uploaded', 'analyse', 'removed'])

const removing = useSubmit(async (fileId) => {
  await removeDependencyFile(props.projectId, fileId)
  emit('removed')
})

const file = ref(null)
const isUploaded = ref(false)

function onRestored(data) {
  isUploaded.value = false
  emit('uploaded', data)
  emit('analyse')
}
// Dockerfile에는 3.12처럼 짧게 적기도 한다.
const otherPython = (item) => {
  const written = item.python_version
  return written && !`${props.pythonVersion}.`.startsWith(`${written}.`) ? written : ''
}
// 함께 분석하는 파일은 모두 보여 준다.
const shown = computed(() => (props.files.length > 1 ? props.files : props.latest ? [props.latest] : []))
const unreadOf = (item) => [...(item.unread ?? []), ...(item.unread_lines ?? [])]
const replace = ref(null)
const { isPending, message, fields, submit } = useSubmit(async () => {
  isUploaded.value = false
  const { data } = await uploadDependencyFile(props.projectId, file.value)
  isUploaded.value = true
  file.value = null
  if (replace.value?.open) replace.value.open = false
  emit('uploaded', data)
  emit('analyse')
})

// 파일이 없는 새 프로젝트는 패키지를 골라 requirements.txt를 만든다.
const picked = ref([])
const making = useSubmit(async () => {
  const lines = picked.value.map((item) => item.requirement).join('\n')
  const made = new File([`${lines}\n`], 'requirements.txt', { type: 'text/plain' })
  const { data } = await uploadDependencyFile(props.projectId, made)
  picked.value = []
  emit('uploaded', data)
  emit('analyse')
})

// 다른 파일을 고르면 이전 파일의 결과를 지운다. 올린 뒤에 비울 때는 완료 문구를 남긴다.
watch(file, (next) => {
  message.value = ''
  fields.value = {}
  if (next) isUploaded.value = false
})
</script>

<template>
  <section class="section stack">
    <h2 class="h2">의존성 파일</h2>
    <div v-if="!latest" class="panel stack">
      <h3 class="make">패키지를 골라 새로 만들기</h3>
      <PackagePicker v-model="picked" />
      <ErrorText v-if="making.message.value">{{ making.message.value }}</ErrorText>
      <div class="actions">
        <button class="btn btn--main" type="button" :disabled="!picked.length || making.isPending.value" @click="making.submit()">
          <span v-if="making.isPending.value" class="spinner" aria-hidden="true" /><AppIcon v-else name="plus" />의존성 파일 만들기
        </button>
      </div>
    </div>
    <h3 v-if="!latest" class="make">쓰던 파일 올리기</h3>
    <p v-if="isUploaded" class="done" role="status">
      <AppIcon name="check" />파일을 저장했습니다.
    </p>
    <div v-if="files.length > 1" class="stack">
      <p class="small"><strong>파일 {{ files.length }}개를 함께 분석합니다.</strong></p>
      <ul class="set">
        <li v-for="item in files" :key="item.id">
          <span><AppIcon name="file" :size="16" /> {{ item.name }}</span>
          <button class="btn btn--small btn--text" type="button" :disabled="removing.isPending.value" @click="removing.submit(item.id)">빼기</button>
        </li>
      </ul>
      <ErrorText v-if="removing.message.value">{{ removing.message.value }}</ErrorText>
    </div>
    <div v-for="item in shown" :key="item.id" class="latest stack">
      <h3 v-if="shown.length > 1" class="make wrap">{{ item.name }}</h3>
      <p class="info-tags">
        <span class="info-tag"><AppIcon name="clock" :size="16" />{{ formatDateTime(item.created_at) }}</span>
        <span class="info-tag">
          <AppIcon :name="fileSource(item.source).icon" :size="16" />{{ fileSource(item.source).text }}
        </span>
        <span v-if="item.format" class="info-tag"><AppIcon name="file" :size="16" />{{ item.format }}에서 읽음</span>
      </p>
      <p v-if="otherPython(item)" class="lines">
        <span>{{ item.format }}의 Python은 {{ otherPython(item) }}이고 프로젝트 설정은 {{ pythonVersion }}입니다. </span>
        <span>분석은 프로젝트 설정으로 합니다. </span>
      </p>
      <template v-if="unreadOf(item).length">
        <p v-if="unreadPackages({ unread: unreadOf(item) }).length"><strong>읽지 못한 패키지가 {{ unreadPackages({ unread: unreadOf(item) }).length }}개 있어 취약점을 확인할 수 없습니다.</strong></p>
        <UnreadItems :unread="unreadOf(item)" />
      </template>
      <CodeBlock
        v-if="item.requirements_txt"
        :code="item.requirements_txt.replace(/ 넣지 못한 항목: \d+개/, '')"
        :filename="item.format ? `${item.name}에서 읽은 패키지 목록` : item.name || 'requirements.txt'"
      />
    </div>

    <FileHistory v-if="latest" :project-id="projectId" :latest="latest" @restored="onRestored" />

    <component :is="latest ? 'details' : 'div'" ref="replace" :class="{ more: latest }">
    <summary v-if="latest">파일 추가하거나 바꾸기</summary>
    <form class="stack" @submit.prevent="submit()">
      <FileDropZone
        v-model="file"
        label="requirements.txt, pyproject.toml, uv.lock 등"
        :hint="FILE_HINT"
        :check="findFileProblem"
        :errors="fields.file"
        :disabled="isPending"
      />
      <dl class="formats small">
        <template v-for="group in FILE_GROUPS" :key="group.label">
          <dt>{{ group.label }}</dt>
          <dd class="info-tags">
            <span v-for="name in group.names" :key="name" class="info-tag">{{ name }}</span>
          </dd>
        </template>
      </dl>
      <p class="small muted lines">
        <span>파일은 읽기만 하고 실행하지 않습니다. </span>
        <span>주소에 든 아이디와 비밀번호는 가리고 저장합니다. </span>
      </p>
      <ErrorText v-if="message && !fields.file">{{ message }}</ErrorText>
      <div class="actions">
        <button class="btn btn--main btn--cta" type="submit" :disabled="isPending || !file">
          <span v-if="isPending" class="spinner" aria-hidden="true" /><AppIcon v-else name="upload" />{{ isPending ? '올리는 중' : '올리고 분석하기' }}
        </button>
      </div>
    </form>
    </component>
  </section>
</template>

<style scoped>
.set li { display: flex; align-items: center; justify-content: space-between; gap: 12px; border-bottom: 1px solid var(--line); }
.make { margin: 0; font-size: var(--fs-body); }
.formats { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 8px 12px; align-items: center; margin: 0; }
.formats dt { font-weight: 700; }
.formats dd { margin: 0; }
.done {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 12px;
  font-weight: 700;
}
</style>
