<script setup>
import { computed, onBeforeUnmount, ref, useAttrs, useId, watch, watchEffect } from 'vue'
import AppIcon from './AppIcon.vue'
import ErrorText from './ErrorText.vue'
import SentenceLines from './SentenceLines.vue'

// 입력 규칙은 미리 늘어놓지 않고, 맞지 않는 값을 넣었을 때 무엇이 틀렸는지 입력란 아래에 보여준다.
// 문제가 있으면 브라우저의 폼 검증에도 알려서 폼마다 따로 확인하지 않아도 제출되지 않는다.
defineOptions({ inheritAttrs: false })

const props = defineProps({
  label: { type: String, required: true },
  hint: { type: String, default: '' },
  // 서버가 돌려준 오류
  errors: { type: Array, default: () => [] },
  // 앞뒤 공백을 뺀 값(비밀번호는 그대로)을 받아 틀린 이유를 돌려주는 함수. 문제가 없으면 빈 값
  check: { type: Function, default: null },
  required: { type: Boolean, default: false },
  type: { type: String, default: 'text' },
  // API 키처럼 가려야 하지만 브라우저가 비밀번호로 저장하면 안 되는 값
  secret: { type: Boolean, default: false },
  multiline: { type: Boolean, default: false },
  // maxlength와 함께 쓰면 "12/500"처럼 글자 수를 보여준다.
  counter: { type: Boolean, default: false },
})
const model = defineModel({ type: String, required: true })

const TYPING_PAUSE = 600

const id = useId()
const attrs = useAttrs()
// maxlength를 그대로 달면 이유 없이 입력이 멈추거나 붙여 넣은 글이 잘리므로 직접 확인한다.
const inputAttrs = computed(() => {
  const { maxlength, ...rest } = attrs
  return rest
})
const input = ref(null)
const isRevealed = ref(false)
const isPasswordShown = ref(false)
const isPassword = computed(() => props.secret || props.type === 'password')
// 글자를 가리는 CSS가 없는 브라우저에서는 비밀번호 칸을 그대로 쓴다.
const masksByStyle = computed(() => props.secret && CSS.supports('-webkit-text-security', 'disc'))
const inputType = computed(() => {
  if (!isPassword.value) return props.type
  return isPasswordShown.value || masksByStyle.value ? 'text' : 'password'
})

const count = computed(() => [...model.value.trim()].length)

const problem = computed(() => {
  const value = isPassword.value ? model.value : model.value.trim()
  if (!value) return props.required ? '입력해 주세요.' : ''
  const length = [...value].length
  if (attrs.maxlength && length > Number(attrs.maxlength)) {
    return `${attrs.maxlength}자까지 쓸 수 있습니다. 지금은 ${length}자입니다.`
  }
  return props.check?.(value) || ''
})
watchEffect(() => input.value?.setCustomValidity(problem.value), { flush: 'post' })

let timer
let typed = model.value
function onInput(event) {
  typed = event.target.value
  model.value = typed
  clearTimeout(timer)
  // 다 쓰기 전에 틀렸다고 하지 않도록 입력을 멈춘 뒤에 보여준다.
  if (typed) timer = setTimeout(() => (isRevealed.value = true), TYPING_PAUSE)
}
// 제출한 뒤 비우는 것처럼 화면이 값을 바꾸면 처음 상태로 되돌린다.
watch(model, (value) => {
  if (value === typed) return
  typed = value
  clearTimeout(timer)
  isRevealed.value = false
})
onBeforeUnmount(() => clearTimeout(timer))

// 제출이 막혔을 때. 브라우저 말풍선 대신 아래에 표시하고 첫 번째 입력란으로 옮긴다.
function onInvalid(event) {
  isRevealed.value = true
  const first = event.target.form?.querySelector('input:invalid, textarea:invalid, select:invalid')
  if (first === event.target) first.focus()
}

// 서버 오류는 그 값을 고치면 지운다.
const rejectedValue = ref(null)
watch(() => props.errors, () => (rejectedValue.value = model.value), { immediate: true })
const shownError = computed(() => {
  if (isRevealed.value && problem.value) return problem.value
  return model.value === rejectedValue.value ? props.errors.join(' ') : ''
})

const describedBy = computed(() => {
  const ids = []
  if (props.hint) ids.push(`${id}-hint`)
  if (shownError.value) ids.push(`${id}-error`)
  return ids.join(' ') || undefined
})
</script>

<template>
  <div class="field">
    <label :for="id">{{ label }}</label>
    <div class="control">
      <component
        :is="multiline ? 'textarea' : 'input'"
        :id="id"
        ref="input"
        v-bind="inputAttrs"
        class="input"
        :class="{ 'input--password': isPassword, 'input--masked': masksByStyle && !isPasswordShown }"
        :type="multiline ? undefined : inputType"
        :required="required"
        :value="model"
        :aria-invalid="shownError ? 'true' : undefined"
        :aria-describedby="describedBy"
        @input="onInput"
        @invalid.prevent="onInvalid"
      />
      <button
        v-if="isPassword"
        class="pw-toggle"
        type="button"
        :aria-label="`${label} ${isPasswordShown ? '숨기기' : '보이기'}`"
        :title="isPasswordShown ? '숨기기' : '보이기'"
        @click="isPasswordShown = !isPasswordShown"
      >
        <AppIcon :name="isPasswordShown ? 'eye-off' : 'eye'" />
      </button>
    </div>
    <span v-if="counter && attrs.maxlength" class="count small" :class="{ 'count--over': count > Number(attrs.maxlength) }">{{ count }}/{{ attrs.maxlength }}</span>
    <p v-if="hint" :id="`${id}-hint`" class="small muted"><SentenceLines :text="hint" /></p>
    <ErrorText v-if="shownError" :id="`${id}-error`" class="small"><SentenceLines :text="shownError" /></ErrorText>
  </div>
</template>

<style scoped>
.count { align-self: flex-end; margin-top: -2px; color: var(--ink-2); font-variant-numeric: tabular-nums; }
.count--over { color: var(--block); font-weight: 700; }
.control {
  position: relative;
  display: flex;
}

.input--masked {
  -webkit-text-security: disc;
}

.input--password {
  padding-right: calc(var(--control) + 2px);
}

/* Edge가 따로 붙이는 보기 버튼과 겹치지 않게 한다. */
.input--password::-ms-reveal {
  display: none;
}

.pw-toggle {
  position: absolute;
  inset: 0 0 0 auto;
  display: grid;
  place-items: center;
  width: var(--control);
  padding: 0;
  border: 0;
  border-radius: var(--radius);
  background: none;
  color: var(--ink-2);
  cursor: pointer;
}

.pw-toggle:hover {
  color: var(--ink);
}
</style>
