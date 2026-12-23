<script setup>
import { reactive, ref, useId, watch } from 'vue'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useSubmit } from '@/composables/useSubmit'
import PackagePicker from './PackagePicker.vue'
import { currentPlatform, PLATFORMS } from './platforms'
import { checkPythonVersion } from './pythonVersion'

const props = defineProps({
  project: { type: Object, default: null },
  submitLabel: { type: String, required: true },
  // 저장 요청을 보내는 함수. 실패하면 이 폼이 오류를 표시한다.
  save: { type: Function, required: true },
  // 고른 AI의 제안. 바뀔 때마다 입력란을 채운다. 새 프로젝트에만 쓴다.
  idea: { type: Object, default: null },
})
const emit = defineEmits(['cancel'])

const platformErrorId = useId()
const form = reactive({
  name: props.project?.name ?? '',
  description: props.project?.description ?? '',
  python_version: props.project?.python_version ?? '',
  platforms: [...(props.project?.platforms ?? [])],
})
const packages = ref([])
// 채우기 전의 입력. 직접 쓰던 글을 되돌릴 수 있게 한다.
const previous = ref(null)
const DEFAULT_PYTHON = '3.12.10'

const snapshot = () => JSON.parse(JSON.stringify({ form, packages: packages.value }))

function restore({ form: values, packages: items }) {
  Object.assign(form, values)
  packages.value = items
}

watch(() => props.idea, (idea) => {
  if (!idea) return
  previous.value = { ...snapshot(), ideaName: idea.name }
  form.name = idea.name
  form.description = [idea.description, '', '주요 기능', ...idea.features.map((text) => `- ${text}`)].join('\n')
  form.python_version ||= DEFAULT_PYTHON
  if (!form.platforms.length) form.platforms = [currentPlatform()]
  packages.value = idea.packages.map((item) => ({ requirement: item.name, purpose: item.reason }))
})

function undo() {
  restore(previous.value)
  previous.value = null
}

const { isPending, message, fields, submit } = useSubmit(() =>
  props.save({ ...form, platforms: [...form.platforms] }, packages.value),
)
</script>

<template>
  <form class="panel stack" @submit.prevent="submit()">
    <div v-if="previous" class="filled" role="status">
      <p class="lines">
        <span>'{{ previous.ideaName }}' 제안으로 채웠습니다. </span>
        <span>Python 버전과 운영체제가 우리 팀과 같은지 확인하세요. </span>
      </p>
      <button class="btn btn--small" type="button" @click="undo">되돌리기</button>
    </div>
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
      :rows="idea ? 8 : 3"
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
    <PackagePicker v-if="!project" v-model="packages" />
    <p v-if="packages.length" class="lines small muted">
      <span>프로젝트를 만들면 고른 패키지 {{ packages.length }}개를 추가 요청으로 올립니다. </span>
      <span>판정을 보고 승인해야 추가됩니다. </span>
    </p>
    <ErrorText v-if="message">{{ message }}</ErrorText>
    <div class="actions actions--end">
      <button class="btn" type="button" :disabled="isPending" @click="emit('cancel')">취소</button>
      <button class="btn btn--main" type="submit" :disabled="isPending">
        {{ isPending ? '저장 중…' : submitLabel }}
      </button>
    </div>
  </form>
</template>

<style scoped>
.filled {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.filled .btn {
  flex: none;
}
</style>
