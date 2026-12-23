<script setup>
import { useId } from 'vue'
import ErrorText from './ErrorText.vue'

// 고를 것이 몇 개뿐일 때 한눈에 보고 고르는 카드. 브라우저의 라디오와 체크박스를 그대로 써서 키보드로도 고를 수 있다.
defineProps({
  label: { type: String, required: true },
  name: { type: String, required: true },
  // [{ value, label }]
  options: { type: Array, required: true },
  // 여러 개를 고르면 체크박스, 하나만 고르면 라디오
  multiple: { type: Boolean, default: false },
  errors: { type: Array, default: () => [] },
})
const model = defineModel({ type: [String, Array], required: true })
const id = useId()
</script>

<template>
  <fieldset class="field" :aria-describedby="errors.length ? `${id}-error` : undefined">
    <legend>{{ label }}</legend>
    <div class="choices">
      <label v-for="option in options" :key="option.value" class="choice">
        <input v-model="model" :type="multiple ? 'checkbox' : 'radio'" :name="name" :value="option.value" :aria-invalid="errors.length ? 'true' : undefined" />
        {{ option.label }}
      </label>
    </div>
    <ErrorText v-if="errors.length" :id="`${id}-error`" class="small">{{ errors.join(' ') }}</ErrorText>
  </fieldset>
</template>

<style scoped>
.choices { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 8px; }
.choice.choice {
  display: inline-flex; align-items: center; gap: 10px; min-height: var(--control); padding: 0 20px 0 16px;
  border: 2px solid var(--line-strong); border-radius: 10px; background: var(--ground);
  font-size: var(--fs-body); font-weight: 500; cursor: pointer;
}
.choice:hover { border-color: var(--brand); }
.choice:has(input:checked) { border-color: var(--brand); background: var(--brand-tint); font-weight: 700; }
.choice:has(input:focus-visible) { outline: 3px solid var(--ink); outline-offset: 2px; }
.choice input { flex: none; width: 1.1em; height: 1.1em; margin: 0; accent-color: var(--brand); outline: none; }
</style>
