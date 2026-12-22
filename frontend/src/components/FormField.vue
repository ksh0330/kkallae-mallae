<script setup>
import { computed, useAttrs, useId } from 'vue'
import ErrorText from './ErrorText.vue'

defineOptions({ inheritAttrs: false })

const props = defineProps({
  label: { type: String, required: true },
  hint: { type: String, default: '' },
  errors: { type: Array, default: () => [] },
  multiline: { type: Boolean, default: false },
})
const model = defineModel({ type: String, required: true })

const id = useId()
const attrs = useAttrs()
// 여러 줄 입력은 제한에 닿으면 이유 없이 멈춘 것처럼 보이므로 글자 수를 함께 보여준다.
const counter = computed(() =>
  props.multiline && attrs.maxlength ? `${model.value.length} / ${attrs.maxlength}자` : '',
)
const describedBy = computed(() => {
  const ids = []
  if (props.hint) ids.push(`${id}-hint`)
  if (props.errors.length) ids.push(`${id}-error`)
  return ids.join(' ') || undefined
})
</script>

<template>
  <div class="field">
    <label :for="id">{{ label }}</label>
    <component
      :is="multiline ? 'textarea' : 'input'"
      :id="id"
      v-bind="$attrs"
      class="input"
      :value="model"
      :aria-invalid="errors.length ? 'true' : undefined"
      :aria-describedby="describedBy"
      @input="model = $event.target.value"
    />
    <p v-if="hint" :id="`${id}-hint`" class="small muted">{{ hint }}</p>
    <p v-if="counter" class="small muted counter">{{ counter }}</p>
    <ErrorText v-if="errors.length" :id="`${id}-error`" class="small">{{ errors.join(' ') }}</ErrorText>
  </div>
</template>

<style scoped>
.counter {
  text-align: right;
}
</style>
