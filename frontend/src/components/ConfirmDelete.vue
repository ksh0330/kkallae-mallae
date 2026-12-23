<script setup>
import { ref } from 'vue'
import AppDialog from '@/components/AppDialog.vue'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import { useSubmit } from '@/composables/useSubmit'

const props = defineProps({
  // 무엇을 지우는지. 예: 글, 댓글
  target: { type: String, required: true },
  remove: { type: Function, required: true },
  small: { type: Boolean, default: false },
})

const dialog = ref(null)
const { isPending, message, submit } = useSubmit(() => props.remove())
</script>

<template>
  <button class="btn" :class="{ 'btn--small': small }" type="button" @click="dialog.open()">
    <AppIcon name="trash" :size="small ? 18 : 20" />{{ target }} 삭제
  </button>
  <AppDialog ref="dialog" :title="`${target} 삭제`">
    <p class="lines">
      <slot><span>이 {{ target }}을 삭제할까요? </span></slot>
      <span>삭제하면 되돌릴 수 없습니다. </span>
    </p>
    <ErrorText v-if="message">{{ message }}</ErrorText>
    <div class="actions actions--end">
      <button class="btn" type="button" :disabled="isPending" @click="dialog.close()">취소</button>
      <button class="btn btn--danger" type="button" :disabled="isPending" @click="submit()">
        <span v-if="isPending" class="spinner" aria-hidden="true" />{{ isPending ? '삭제하는 중' : '삭제하기' }}
      </button>
    </div>
  </AppDialog>
</template>
