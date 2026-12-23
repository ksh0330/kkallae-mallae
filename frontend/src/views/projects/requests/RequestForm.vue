<script setup>
import { reactive, ref } from 'vue'
import { isTimeout } from '@/api/errors'
import { createPackageRequest } from '@/api/projects'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useSubmit } from '@/composables/useSubmit'
import PackageCombobox from '@/views/packages/PackageCombobox.vue'
import PackageSuggestions from '../PackageSuggestions.vue'
import { packageKey } from '../pickedPackages'

const props = defineProps({
  projectId: { type: String, required: true },
  // 패키지 화면에서 고른 이름
  packageName: { type: String, default: '' },
})
const emit = defineEmits(['created', 'timeout', 'cancel'])

const form = reactive({ raw_text: props.packageName, purpose: '' })
const isTimedOut = ref(false)
let filledPurpose = ''

function pick(item) {
  form.raw_text = item.name
  // 직접 쓴 이유는 지우지 않는다.
  if (item.reason && (!form.purpose.trim() || form.purpose === filledPurpose)) {
    form.purpose = filledPurpose = item.reason
  }
}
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
    <PackageCombobox
      v-model="form.raw_text"
      label="추가할 패키지"
      name="raw_text"
      placeholder="pip install python-jose"
      maxlength="500"
      required
      :errors="fields.raw_text"
      @pick="pick"
    />
    <details>
      <summary>용도로 패키지 선택</summary>
      <PackageSuggestions :project-id="projectId" :picked="[packageKey(form.raw_text)]" @pick="pick" />
    </details>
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
    <p v-if="isPending" class="lines small muted" role="status">
      <span>PyPI와 취약점 목록을 확인하고 있습니다. </span>
      <span>30초 정도 걸릴 수 있습니다. </span>
    </p>
    <p class="lines" v-if="isTimedOut" role="alert">
      <span>응답이 늦어지고 있습니다. </span>
      <span>요청이 이미 등록됐을 수 있습니다. </span>
      <span>다시 올리기 전에 아래 목록을 확인하세요. </span>
    </p>
    <div class="actions actions--end">
      <button class="btn" type="button" :disabled="isPending" @click="emit('cancel')">취소</button>
      <button class="btn btn--main" type="submit" :disabled="isPending">
        {{ isPending ? '판정 중…' : '추가 요청' }}
      </button>
    </div>
  </form>
</template>

<style scoped>
summary {
  padding-block: 10px;
  font-weight: 600;
  cursor: pointer;
}
</style>
