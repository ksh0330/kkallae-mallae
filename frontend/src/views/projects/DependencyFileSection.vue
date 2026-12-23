<script setup>
import { ref, watch } from 'vue'
import { uploadDependencyFile } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import FileDropZone from '@/components/FileDropZone.vue'
import { useSubmit } from '@/composables/useSubmit'
import { DEPENDENCY_FILE } from './dependencyFile'
import { formatDateTime } from './format'

const props = defineProps({
  projectId: { type: String, required: true },
  latest: { type: Object, default: null },
})
const emit = defineEmits(['uploaded', 'analyse'])

const file = ref(null)
const isUploaded = ref(false)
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
    <p v-if="!latest" class="small muted">프로젝트가 쓰는 패키지와 버전을 적은 목록입니다. 지금은 Python의 {{ DEPENDENCY_FILE.name }}를 지원합니다.</p>
    <p v-if="isUploaded" class="done" role="status">
      <AppIcon name="check" />파일을 저장했습니다.
    </p>
    <div v-if="latest" class="latest">
      <p class="info-tags">
        <span class="info-tag"><AppIcon name="clock" :size="16" />{{ formatDateTime(latest.created_at) }}</span>
        <span class="info-tag">
          <AppIcon :name="latest.source === 'request' ? 'check' : 'upload'" :size="16" />
          {{ latest.source === 'request' ? '추가 요청 승인으로 등록' : '파일 업로드로 등록' }}
        </span>
      </p>
    </div>

    <component :is="latest ? 'details' : 'div'" ref="replace" :class="{ more: latest }">
    <summary v-if="latest">새 파일로 바꾸기</summary>
    <form class="stack" @submit.prevent="submit()">
      <FileDropZone
        v-model="file"
        :label="`${DEPENDENCY_FILE.name} 파일`"
        :hint="DEPENDENCY_FILE.hint"
        :extensions="DEPENDENCY_FILE.extensions"
        :max-bytes="DEPENDENCY_FILE.maxBytes"
        :errors="fields.file"
        :disabled="isPending"
      />
      <ErrorText v-if="message && !fields.file">{{ message }}</ErrorText>
      <div class="actions">
        <button class="btn btn--main" type="submit" :disabled="isPending || !file">
          <span v-if="isPending" class="spinner" aria-hidden="true" /><AppIcon v-else name="upload" />{{ isPending ? '올리는 중' : '올리고 분석하기' }}
        </button>
      </div>
      <p class="small muted">인터넷 주소에 든 아이디와 비밀번호는 가리고 저장합니다.</p>
      <p v-if="latest" class="small muted">지금 파일의 확인값(SHA-256): <code>{{ latest.content_sha256 }}</code></p>
    </form>
    </component>
  </section>
</template>

<style scoped>
.done {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 12px;
  font-weight: 700;
}
</style>
