<script setup>
import { reactive, ref } from 'vue'
import { isTimeout } from '@/api/errors'
import { createPackageRequest } from '@/api/projects'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useSubmit } from '@/composables/useSubmit'

const props = defineProps({
  projectId: { type: String, required: true },
  // 패키지 화면에서 고른 이름
  packageName: { type: String, default: '' },
})
const emit = defineEmits(['created', 'timeout', 'cancel'])

const form = reactive({ raw_text: props.packageName, purpose: '' })
const isTimedOut = ref(false)
const { isPending, message, fields, submit } = useSubmit(async () => {
  isTimedOut.value = false
  let data
  try {
    data = (await createPackageRequest(props.projectId, { ...form })).data
  } catch (error) {
    if (!isTimeout(error)) throw error
    isTimedOut.value = true
    emit('timeout')
    return
  }
  form.raw_text = ''
  form.purpose = ''
  emit('created', data)
})
</script>

<template>
  <form class="panel stack" @submit.prevent="submit()">
    <FormField
      v-model="form.raw_text"
      label="추가할 패키지"
      name="raw_text"
      placeholder="pip install python-jose"
      hint="AI가 알려준 설치 명령을 붙여 넣거나 패키지 이름을 하나만 입력하세요. requests>=2.32처럼 버전도 적을 수 있습니다."
      maxlength="500"
      autocomplete="off"
      autocapitalize="none"
      spellcheck="false"
      required
      :errors="fields.raw_text"
    />
    <FormField
      v-model="form.purpose"
      label="필요한 이유"
      name="purpose"
      rows="2"
      maxlength="1000"
      multiline
      required
      :errors="fields.purpose"
    />
    <ErrorText v-if="message">{{ message }}</ErrorText>
    <p v-if="isPending" class="small muted" role="status">PyPI와 취약점 목록을 확인하고 있습니다. 30초 정도 걸릴 수 있습니다.</p>
    <p v-if="isTimedOut" role="alert">
      응답이 늦어지고 있습니다. 요청이 이미 등록됐을 수 있으니 다시 올리기 전에 아래 목록을 확인하세요.
    </p>
    <div class="actions">
      <button class="btn" type="button" :disabled="isPending" @click="emit('cancel')">취소</button>
      <button class="btn btn--main" type="submit" :disabled="isPending">
        {{ isPending ? '판정 중…' : '추가 요청' }}
      </button>
    </div>
  </form>
</template>
