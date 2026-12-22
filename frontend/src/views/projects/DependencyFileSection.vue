<script setup>
import { ref, useId } from 'vue'
import { uploadDependencyFile } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import { useSubmit } from '@/composables/useSubmit'
import { formatDateTime } from './format'

const props = defineProps({
  projectId: { type: String, required: true },
  latest: { type: Object, default: null },
})
const emit = defineEmits(['uploaded'])

const inputId = useId()
const input = ref(null)
const file = ref(null)
const isUploaded = ref(false)
const { isPending, message, fields, submit } = useSubmit(async () => {
  isUploaded.value = false
  const { data } = await uploadDependencyFile(props.projectId, file.value)
  isUploaded.value = true
  file.value = null
  input.value.value = ''
  emit('uploaded', data)
})
</script>

<template>
  <section class="section stack">
    <h2 class="h2">의존성 파일</h2>
    <p class="lines small muted">
      <span>프로젝트가 쓰는 패키지와 버전을 적은 목록입니다. </span>
      <span>Python에서는 보통 requirements.txt라고 부릅니다. </span>
    </p>
    <dl v-if="latest" class="facts">
      <dt>최근 등록</dt>
      <dd>{{ formatDateTime(latest.created_at) }}</dd>
      <dt>등록 방법</dt>
      <dd>{{ latest.source === 'request' ? '추가 요청 승인' : '파일 업로드' }}</dd>
      <dt>내용 확인값</dt>
      <dd><code :title="latest.content_sha256">{{ latest.content_sha256.slice(0, 12) }}…</code></dd>
    </dl>
    <p v-else class="lines state">
      <span>아직 등록한 파일이 없습니다. </span>
      <span>requirements.txt를 올려 주세요. </span>
    </p>

    <form class="stack" @submit.prevent="submit()">
      <div class="field">
        <label :for="inputId">requirements.txt 파일</label>
        <input
          :id="inputId"
          ref="input"
          class="input file-input"
          type="file"
          accept=".txt,text/plain"
          required
          :aria-describedby="fields.file ? `${inputId}-hint ${inputId}-error` : `${inputId}-hint`"
          :aria-invalid="fields.file ? 'true' : undefined"
          @change="file = $event.target.files[0] || null"
        />
        <p :id="`${inputId}-hint`" class="lines small muted">
          <span>텍스트 파일(UTF-8), 100KB와 100줄까지 올릴 수 있습니다. </span>
          <span>인터넷 주소에 든 아이디와 비밀번호는 가린 뒤 저장합니다. </span>
        </p>
        <ErrorText v-if="fields.file" :id="`${inputId}-error`" class="small">
          {{ fields.file.join(' ') }}
        </ErrorText>
      </div>
      <ErrorText v-if="message && !fields.file">{{ message }}</ErrorText>
      <p v-if="isUploaded" role="status">파일을 등록했습니다.</p>
      <div class="actions">
        <button class="btn btn--main" type="submit" :disabled="isPending || !file">
          <AppIcon name="upload" />{{ isPending ? '올리는 중…' : '파일 올리기' }}
        </button>
      </div>
    </form>
  </section>
</template>

<style scoped>
.file-input {
  max-width: 100%;
}
</style>
