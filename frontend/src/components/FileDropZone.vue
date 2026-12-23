<script setup>
import { computed, onBeforeUnmount, onMounted, ref, useId, useTemplateRef } from 'vue'
import AppIcon from './AppIcon.vue'
import ErrorText from './ErrorText.vue'

// 파일 하나를 끌어다 놓거나 눌러서 고른다. 올리는 일은 이 컴포넌트를 쓰는 화면이 한다.
const props = defineProps({
  label: { type: String, required: true },
  hint: { type: String, default: '' },
  // 점을 포함한 소문자 확장자. 예: ['.txt']
  extensions: { type: Array, required: true },
  maxBytes: { type: Number, required: true },
  // 서버가 돌려준 오류
  errors: { type: Array, default: () => [] },
  disabled: { type: Boolean, default: false },
})
const model = defineModel({ type: Object, default: null })

const id = useId()
const zone = useTemplateRef('zone')
const input = useTemplateRef('input')
const pickButton = useTemplateRef('pickButton')
const problem = ref('')
// 파일을 끌고 있는 위치. 영역 안이면 'over', 화면의 다른 곳이면 'page'
const drag = ref('')

const errorText = computed(() => problem.value || props.errors.join(' '))
const describedBy = computed(
  () => [props.hint && `${id}-hint`, errorText.value && `${id}-error`].filter(Boolean).join(' ') || undefined,
)

function formatSize(bytes) {
  return bytes < 1024 ? `${bytes}B` : `${Math.ceil((bytes / 1024) * 10) / 10}KB`
}

function findProblem(files) {
  if (files.length > 1) return '파일을 하나만 골라 주세요.'
  const [{ name, size }] = files
  if (!props.extensions.some((extension) => name.toLowerCase().endsWith(extension))) {
    return `${props.extensions.join(', ')} 파일만 올릴 수 있습니다. 고른 파일: ${name}`
  }
  if (!size) return `내용이 없는 파일입니다. 고른 파일: ${name}`
  if (size > props.maxBytes) {
    return `${formatSize(props.maxBytes)}까지 올릴 수 있습니다. 고른 파일은 ${formatSize(size)}입니다.`
  }
  return ''
}

function choose(files) {
  if (!files.length) return
  problem.value = findProblem(files)
  // 잘못 고른 파일 대신 이전 파일이 올라가지 않게 비운다.
  model.value = problem.value ? null : files[0]
}

function onChange(event) {
  choose([...event.target.files])
  // 같은 파일을 고쳐서 다시 골라도 change가 일어나게 한다.
  event.target.value = ''
}

function remove() {
  model.value = null
  problem.value = ''
  pickButton.value.focus()
}

// 영역 밖에 놓아도 브라우저가 파일을 열지 않도록 화면 전체에서 받는다.
const hasFiles = (event) => event.dataTransfer?.types.includes('Files')
const canDrop = (event) => !props.disabled && zone.value.contains(event.target)

function onDragover(event) {
  if (!hasFiles(event)) return
  event.preventDefault()
  drag.value = canDrop(event) ? 'over' : 'page'
  event.dataTransfer.dropEffect = canDrop(event) ? 'copy' : 'none'
}
function onDragleave(event) {
  if (!event.relatedTarget) drag.value = ''
}
function onDrop(event) {
  if (!hasFiles(event)) return
  event.preventDefault()
  drag.value = ''
  if (canDrop(event)) choose([...event.dataTransfer.files])
}

onMounted(() => {
  window.addEventListener('dragover', onDragover)
  window.addEventListener('dragleave', onDragleave)
  window.addEventListener('drop', onDrop)
})
onBeforeUnmount(() => {
  window.removeEventListener('dragover', onDragover)
  window.removeEventListener('dragleave', onDragleave)
  window.removeEventListener('drop', onDrop)
})
</script>

<template>
  <div class="field">
    <span :id="`${id}-label`" class="label-text">{{ label }}</span>
    <div
      ref="zone"
      class="drop"
      :class="{ 'drop--page': drag === 'page' && !disabled, 'drop--over': drag === 'over', 'drop--filled': model }"
      role="group"
      :aria-labelledby="`${id}-label`"
      :aria-describedby="describedBy"
    >
      <input ref="input" type="file" hidden :accept="extensions.join(',')" @change="onChange" />
      <span class="drop__icon"><AppIcon :name="model ? 'file' : 'upload'" :size="24" /></span>
      <p class="drop__text" role="status">
        <template v-if="drag === 'over'">여기에 놓으세요</template>
        <template v-else-if="model">
          <strong>{{ model.name }}</strong>
          <span class="small muted">{{ formatSize(model.size) }}</span>
        </template>
        <span v-else class="drop__guide">파일을 여기에 끌어다 놓으세요</span>
      </p>
      <div class="drop__buttons">
        <button ref="pickButton" class="btn" type="button" :disabled="disabled" @click="input.click()">
          {{ model ? '다시 고르기' : '파일 선택' }}
        </button>
        <button v-if="model" class="btn" type="button" :disabled="disabled" @click="remove">
          <AppIcon name="close" />빼기
        </button>
      </div>
    </div>
    <p v-if="hint" :id="`${id}-hint`" class="small muted">{{ hint }}</p>
    <ErrorText v-if="errorText" :id="`${id}-error`" class="small">{{ errorText }}</ErrorText>
  </div>
</template>

<style scoped>
.label-text { font-weight: 600; font-size: var(--fs-label); }
.drop {
  display: grid; justify-items: center; gap: 12px; padding: 24px 16px; text-align: center;
  border: 2px dashed var(--line-strong); border-radius: 12px; background: var(--ground);
}
.drop--filled { border-style: solid; border-color: var(--brand); }
.drop--page { border-color: var(--brand); }
.drop--over { border-style: solid; border-color: var(--brand); background: var(--brand-tint); }
.drop__icon {
  display: grid; place-items: center; width: 48px; height: 48px;
  border-radius: 50%; background: var(--brand-tint); color: var(--brand);
}
.drop--over .drop__icon { background: var(--brand); color: var(--on-brand); }
.drop__text { max-width: 100%; }
.drop__text strong, .drop__text .small { display: block; }
.drop__buttons { display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; }
/* 휴대폰처럼 끌어다 놓을 수 없는 기기에는 버튼만 보여준다. */
@media (hover: none) and (pointer: coarse) { .drop__guide { display: none; } }
@media (prefers-reduced-motion: no-preference) {
  .drop, .drop__icon { transition: background-color .15s, border-color .15s, color .15s, transform .15s; }
  .drop--over .drop__icon { transform: translateY(-4px); }
}
</style>
