<script setup>
import { computed, useId } from 'vue'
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
    <ErrorText v-if="errors.length" :id="`${id}-error`" class="small">{{ errors.join(' ') }}</ErrorText>
  </div>
</template>
