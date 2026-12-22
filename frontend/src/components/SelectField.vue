<script setup>
import { useId } from 'vue'
import ErrorText from './ErrorText.vue'

defineProps({
  label: { type: String, required: true },
  // [{ value, label }]
  options: { type: Array, required: true },
  emptyLabel: { type: String, default: '선택 안 함' },
  errors: { type: Array, default: () => [] },
})
const model = defineModel({ type: String, required: true })
const id = useId()
</script>

<template>
  <div class="field">
    <label :for="id">{{ label }}</label>
    <select
      :id="id"
      v-model="model"
      class="input"
      :aria-invalid="errors.length ? 'true' : undefined"
      :aria-describedby="errors.length ? `${id}-error` : undefined"
    >
      <option value="">{{ emptyLabel }}</option>
      <option v-for="option in options" :key="option.value" :value="option.value">{{ option.label }}</option>
    </select>
    <ErrorText v-if="errors.length" :id="`${id}-error`" class="small">{{ errors.join(' ') }}</ErrorText>
  </div>
</template>
