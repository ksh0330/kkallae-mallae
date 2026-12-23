<script setup>
import { onMounted, ref } from 'vue'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useSubmit } from '@/composables/useSubmit'
import { useLimitNotice } from './useLimitNotice'

// 댓글 쓰기, 대댓글 쓰기, 댓글 수정이 함께 쓰는 입력란
const props = defineProps({
  label: { type: String, required: true },
  action: { type: String, default: '등록' },
  initial: { type: String, default: '' },
  // 내용을 받아 저장하는 함수
  save: { type: Function, required: true },
  // 눌러서 연 입력란. 바로 쓸 수 있게 옮겨 가고 취소 버튼을 둔다.
  inline: { type: Boolean, default: false },
})
const emit = defineEmits(['cancel'])

const body = ref(props.initial)
const form = ref(null)
useLimitNotice('댓글', () => body.value, 2000)
const { isPending, message, fields, submit } = useSubmit(async () => {
  await props.save(body.value)
  body.value = props.initial
})
onMounted(() => props.inline && form.value.querySelector('textarea').focus())
</script>

<template>
  <form ref="form" class="stack" @submit.prevent="submit()" @keydown.esc="inline && emit('cancel')">
    <FormField v-model="body" :label="label" name="body" rows="3" maxlength="2000" placeholder="코드는 ``` 줄 사이에 적으면 코드 블록으로 보입니다." multiline required :errors="fields.body" />
    <!-- 대댓글을 쓰는 사이에 댓글이 지워지면 parent 오류가 온다. -->
    <ErrorText v-if="message">{{ fields.parent?.join(' ') || message }}</ErrorText>
    <div class="actions actions--end">
      <button v-if="inline" class="btn" type="button" :disabled="isPending" @click="emit('cancel')">취소</button>
      <button class="btn btn--main" type="submit" :disabled="isPending">
        <span v-if="isPending" class="spinner" aria-hidden="true" />{{ isPending ? '저장하는 중' : action }}
      </button>
    </div>
  </form>
</template>
