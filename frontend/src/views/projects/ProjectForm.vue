<script setup>
import { reactive, useId } from 'vue'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useSubmit } from '@/composables/useSubmit'
import { PLATFORMS } from './platforms'
import { checkPythonVersion } from './pythonVersion'

const props = defineProps({
  project: { type: Object, default: null },
  submitLabel: { type: String, required: true },
  // 저장 요청을 보내는 함수. 실패하면 이 폼이 오류를 표시한다.
  save: { type: Function, required: true },
})
const emit = defineEmits(['cancel'])

const platformErrorId = useId()
const form = reactive({
  name: props.project?.name ?? '',
  description: props.project?.description ?? '',
  python_version: props.project?.python_version ?? '',
  platforms: [...(props.project?.platforms ?? [])],
})
const { isPending, message, fields, submit } = useSubmit(() =>
  props.save({ ...form, platforms: [...form.platforms] }),
)
</script>

<template>
  <form class="panel stack" @submit.prevent="submit()">
    <FormField
      v-model="form.name"
      label="이름"
      name="name"
      maxlength="100"
      autocomplete="off"
      required
      :errors="fields.name"
    />
    <FormField
      v-model="form.description"
      label="설명 (선택)"
      name="description"
      rows="3"
      maxlength="1000"
      multiline
      :errors="fields.description"
    />
    <FormField
      v-model="form.python_version"
      label="Python 버전"
      name="python_version"
      placeholder="3.11.9"
      maxlength="20"
      :check="checkPythonVersion"
      autocomplete="off"
      required
      :errors="fields.python_version"
    />
    <fieldset class="field" :aria-describedby="fields.platforms ? platformErrorId : undefined">
      <legend>팀원이 쓰는 운영체제 (모두 선택)</legend>
      <div v-for="platform in PLATFORMS" :key="platform.value">
        <label>
          <input v-model="form.platforms" type="checkbox" name="platforms" :value="platform.value" />
          {{ platform.label }}
        </label>
      </div>
      <ErrorText v-if="fields.platforms" :id="platformErrorId" class="small">
        {{ fields.platforms.join(' ') }}
      </ErrorText>
    </fieldset>
    <ErrorText v-if="message">{{ message }}</ErrorText>
    <div class="actions actions--end">
      <button class="btn" type="button" :disabled="isPending" @click="emit('cancel')">취소</button>
      <button class="btn btn--main" type="submit" :disabled="isPending">
        {{ isPending ? '저장 중…' : submitLabel }}
      </button>
    </div>
  </form>
</template>
