<script setup>
import { computed, onBeforeUnmount, reactive, ref, watch } from 'vue'
import { onBeforeRouteLeave, onBeforeRouteUpdate } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'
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

const form = reactive({
  name: props.project?.name ?? '',
  description: props.project?.description ?? '',
  python_version: props.project?.python_version ?? '',
  platforms: [...(props.project?.platforms ?? [])],
})
const packages = ref([])
// 채우기 전의 입력. 직접 쓰던 글을 되돌릴 수 있게 한다.
const previous = ref(null)
let filled = {}
const DEFAULT_PYTHON = '3.12.10'

const snapshot = () => JSON.parse(JSON.stringify({ form, packages: packages.value }))

function restore({ form: values, packages: items }) {
  Object.assign(form, values)
  packages.value = items
}

watch(() => props.idea, (idea) => {
  if (!idea) return
  previous.value = { ...snapshot(), ideaName: idea.name }
  // 직접 적은 칸은 덮어쓰지 않는다. 비었거나 앞 제안이 채운 칸만 바꾼다.
  const next = {
    name: idea.name,
    description: [idea.description, '', '주요 기능', ...idea.features.map((text) => `- ${text}`)].join('\n'),
  }
  previous.value.kept = false
  for (const key of ['name', 'description']) {
    if (!form[key].trim() || form[key] === filled[key]) form[key] = filled[key] = next[key]
    else previous.value.kept = true
  }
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

const platformError = ref('')
watch(() => form.platforms, () => {
  platformError.value = ''
  delete fields.value.platforms
})

const platformErrors = computed(() => (platformError.value ? [platformError.value] : fields.value.platforms ?? []))

function togglePlatform(value) {
  form.platforms = form.platforms.includes(value)
    ? form.platforms.filter((item) => item !== value)
    : [...form.platforms, value]
}

let isSaving = false
let isLeaving = false
const initial = JSON.stringify(snapshot())
const isDirty = () => JSON.stringify(snapshot()) !== initial
const confirmLeave = () => window.confirm('작성 중인 내용이 있어요. 나가면 사라져요. 나갈까요?')
// 홈 같은 다른 화면으로 옮길 때 한 번 묻는다.
function guard() {
  if (isSaving || isLeaving || !isDirty()) return true
  return confirmLeave()
}
onBeforeRouteLeave(guard)
onBeforeRouteUpdate(guard)

function cancel() {
  if (isDirty() && !confirmLeave()) return
  isLeaving = true
  emit('cancel')
}

async function send() {
  if (!form.platforms.length) {
    platformError.value = '운영체제를 하나 이상 고르세요.'
    return
  }
  isSaving = true
  await submit()
  isSaving = false
}

// 쓰던 중에 새로고침하거나 창을 닫으면 브라우저가 한 번 묻는다.
function warn(event) {
  if (!isSaving && isDirty()) event.preventDefault()
}
window.addEventListener('beforeunload', warn)
onBeforeUnmount(() => window.removeEventListener('beforeunload', warn))
</script>

<template>
  <form class="panel stack" @submit.prevent="send">
    <div v-if="previous" class="filled" role="status">
      <p class="lines">
        <span>'{{ previous.ideaName }}' 제안으로 채웠습니다. </span>
        <span v-if="previous.kept">직접 적은 칸은 그대로 두었어요. </span>
        <span>Python 버전과 운영체제를 확인하세요. </span>
      </p>
      <button class="btn btn--small btn--text" type="button" @click="undo">되돌리기</button>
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
    <fieldset class="field" :aria-describedby="platformErrors.length ? 'platforms-error' : undefined">
      <legend>쓰는 운영체제 (모두 선택)</legend>
      <div class="os">
        <button
          v-for="option in PLATFORMS"
          :key="option.value"
          class="btn os__item"
          type="button"
          :aria-pressed="form.platforms.includes(option.value)"
          @click="togglePlatform(option.value)"
        >
          <AppIcon :name="form.platforms.includes(option.value) ? 'check' : 'plus'" :size="18" />{{ option.label }}
        </button>
      </div>
      <ErrorText v-if="platformErrors.length" id="platforms-error" class="small">{{ platformErrors.join(' ') }}</ErrorText>
    </fieldset>
    <PackagePicker v-if="!project" v-model="packages" />
    <p v-if="packages.length" class="small muted">고른 패키지 {{ packages.length }}개는 만든 뒤 판정을 보고 승인하면 추가됩니다.</p>
    <ErrorText v-if="message">{{ message }}</ErrorText>
    <div class="actions actions--end">
      <button class="btn" type="button" :disabled="isPending" @click="cancel">취소</button>
      <button class="btn btn--main" type="submit" :disabled="isPending">
        <span v-if="isPending" class="spinner" aria-hidden="true" />{{ isPending ? '저장하는 중' : submitLabel }}
      </button>
    </div>
  </form>
</template>

<style scoped>
.os {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 10rem));
  gap: 8px;
  margin-top: 8px;
}

.os__item {
  min-height: var(--control);
  border: 2px solid var(--line-strong);
  background: var(--ground);
}

.os__item {
  padding-inline: 4px;
  white-space: nowrap;
}

/* 좁은 화면에서는 이름이 끊기지 않게 아이콘을 뺀다. 켜짐은 채운 색으로 보인다. */
@media (max-width: 479px) {
  .os__item :deep(svg) {
    display: none;
  }
}

.os__item[aria-pressed='true'] {
  border-color: var(--brand);
  background: var(--brand);
  color: var(--on-brand);
}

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
