<script setup>
import { ref, watch } from 'vue'
import { uploadDependencyFile } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import FileDropZone from '@/components/FileDropZone.vue'
import { useSubmit } from '@/composables/useSubmit'
import { formatDateTime } from './format'

// 서버의 projects/validators.py와 같은 크기. 줄 수와 글자 형식은 서버가 확인한다.
const MAX_FILE_BYTES = 100 * 1024

const props = defineProps({
  projectId: { type: String, required: true },
  latest: { type: Object, default: null },
})
const emit = defineEmits(['uploaded'])

const file = ref(null)
const isUploaded = ref(false)
const { isPending, message, fields, submit } = useSubmit(async () => {
  isUploaded.value = false
  const { data } = await uploadDependencyFile(props.projectId, file.value)
  isUploaded.value = true
  file.value = null
  emit('uploaded', data)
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
    <p class="small muted">프로젝트가 쓰는 패키지와 버전을 적은 목록(requirements.txt)입니다.</p>
    <div v-if="latest" class="latest">
      <p class="info-tags">
        <span class="info-tag"><AppIcon name="clock" :size="16" />{{ formatDateTime(latest.created_at) }}</span>
        <span class="info-tag">
          <AppIcon :name="latest.source === 'request' ? 'check' : 'upload'" :size="16" />
          {{ latest.source === 'request' ? '추가 요청 승인으로 등록' : '파일 업로드로 등록' }}
        </span>
      </p>
      <details class="more small">
        <summary>파일 내용 확인값</summary>
        <p class="lines muted">
          <span>내용이 같은 파일은 이 값(SHA-256)도 같습니다. </span>
          <span><code>{{ latest.content_sha256 }}</code></span>
        </p>
      </details>
    </div>
    <p v-else>아직 등록한 파일이 없습니다.</p>

    <form class="stack" @submit.prevent="submit()">
      <FileDropZone
        v-model="file"
        :label="latest ? '새 파일로 바꾸기' : 'requirements.txt 파일'"
        hint=".txt(UTF-8) · 100KB, 100줄까지"
        :extensions="['.txt']"
        :max-bytes="MAX_FILE_BYTES"
        :errors="fields.file"
        :disabled="isPending"
      />
      <ErrorText v-if="message && !fields.file">{{ message }}</ErrorText>
      <p v-if="isUploaded" class="done" role="status"><AppIcon name="check" />파일을 등록했습니다.</p>
      <div class="actions">
        <button class="btn btn--main" type="submit" :disabled="isPending || !file">
          <span v-if="isPending" class="spinner" aria-hidden="true" /><AppIcon v-else name="upload" />{{ isPending ? '올리는 중' : '파일 올리기' }}
        </button>
      </div>
      <p class="small muted">인터넷 주소에 든 아이디와 비밀번호는 가리고 저장합니다.</p>
    </form>
  </section>
</template>

<style scoped>
.done {
  display: flex;
  align-items: center;
  gap: 6px;
}
</style>
