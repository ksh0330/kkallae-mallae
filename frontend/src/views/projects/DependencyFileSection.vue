<script setup>
import { computed, ref, watch } from 'vue'
import { uploadDependencyFile } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import CodeBlock from '@/components/CodeBlock.vue'
import ErrorText from '@/components/ErrorText.vue'
import FileDropZone from '@/components/FileDropZone.vue'
import { useSubmit } from '@/composables/useSubmit'
import { FILE_FORMATS, FILE_HINT, fileSource, findFileProblem, unreadPackages } from './dependencyFile'
import FileHistory from './FileHistory.vue'
import { formatDateTime } from './format'
import UnreadItems from './UnreadItems.vue'

const props = defineProps({
  projectId: { type: String, required: true },
  latest: { type: Object, default: null },
  // 분석에 쓰는 프로젝트의 Python 버전
  pythonVersion: { type: String, required: true },
})
const emit = defineEmits(['uploaded', 'analyse'])

const file = ref(null)
const isUploaded = ref(false)
// 다른 형식에서 넣지 못한 항목과 requirements.txt에서 읽지 못한 줄
const unread = computed(() => [...(props.latest?.unread ?? []), ...(props.latest?.unread_lines ?? [])])
const unreadCount = computed(() => unreadPackages({ unread: unread.value }).length)

function onRestored(data) {
  isUploaded.value = false
  emit('uploaded', data)
  emit('analyse')
}
// Dockerfile에는 3.12처럼 짧게 적기도 한다.
const otherPython = computed(() => {
  const written = props.latest?.python_version
  return written && !`${props.pythonVersion}.`.startsWith(`${written}.`) ? written : ''
})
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
    <p v-if="isUploaded" class="done" role="status">
      <AppIcon name="check" />파일을 저장했습니다.
    </p>
    <div v-if="latest" class="latest">
      <p class="info-tags">
        <span class="info-tag"><AppIcon name="clock" :size="16" />{{ formatDateTime(latest.created_at) }}</span>
        <span class="info-tag">
          <AppIcon :name="fileSource(latest.source).icon" :size="16" />{{ fileSource(latest.source).text }}
        </span>
        <span v-if="latest.format" class="info-tag"><AppIcon name="file" :size="16" />{{ latest.format }}에서 읽음</span>
      </p>
      <p v-if="otherPython" class="lines">
        <span>{{ latest.format }}의 Python은 {{ otherPython }}이고 프로젝트 설정은 {{ pythonVersion }}입니다. </span>
        <span>분석은 프로젝트 설정으로 합니다. </span>
      </p>
      <template v-if="unread.length">
        <p v-if="unreadCount"><strong>읽지 못한 패키지 {{ unreadCount }}개는 취약점을 확인할 수 없어요.</strong></p>
        <UnreadItems :unread="unread" />
      </template>
    </div>
    <CodeBlock v-if="latest?.requirements_txt" :code="latest.requirements_txt" filename="requirements.txt" />

    <FileHistory v-if="latest" :project-id="projectId" :latest="latest" @restored="onRestored" />

    <component :is="latest ? 'details' : 'div'" ref="replace" :class="{ more: latest }">
    <summary v-if="latest">새 파일 올리기</summary>
    <form class="stack" @submit.prevent="submit()">
      <FileDropZone
        v-model="file"
        label="requirements.txt, pyproject.toml, uv.lock 등"
        :hint="FILE_HINT"
        :check="findFileProblem"
        :errors="fields.file"
        :disabled="isPending"
      />
      <details class="more small">
        <summary>올릴 수 있는 파일 {{ FILE_FORMATS.length }}가지</summary>
        <ul class="formats">
          <li v-for="format in FILE_FORMATS" :key="format.name"><strong>{{ format.name }}</strong> {{ format.reads }}</li>
        </ul>
        <p class="lines muted">
          <span>파일은 읽기만 하고 실행하지 않습니다. </span>
          <span>읽은 패키지는 requirements.txt로 바꿔 저장합니다. </span>
          <span>인터넷 주소에 든 아이디와 비밀번호는 가리고 저장합니다. </span>
        </p>
        <p v-if="latest" class="muted">지금 파일의 확인값(SHA-256): <code>{{ latest.content_sha256 }}</code></p>
      </details>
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
.formats { display: grid; gap: 6px; margin-bottom: 12px; }
.formats strong { display: inline-block; min-width: 10em; }
.done {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 12px;
  font-weight: 700;
}
</style>
