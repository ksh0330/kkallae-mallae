<script setup>
import { reactive } from 'vue'
import { createPackageRequest } from '@/api/projects'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useSubmit } from '@/composables/useSubmit'

const props = defineProps({
  projectId: { type: String, required: true },
})
const emit = defineEmits(['created'])

const form = reactive({ raw_text: '', purpose: '' })
const { isPending, message, fields, submit } = useSubmit(async () => {
  const { data } = await createPackageRequest(props.projectId, { ...form })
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
      hint="AI가 알려준 설치 명령이나 requests>=2.32 같은 요구사항 하나를 입력하세요."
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
    <p v-if="isPending" class="small muted" role="status">판정하고 있습니다. 1분쯤 걸릴 수 있습니다.</p>
    <div class="actions">
      <button class="btn btn--main" type="submit" :disabled="isPending">
        {{ isPending ? '판정 중…' : '추가 요청' }}
      </button>
    </div>
  </form>
</template>
