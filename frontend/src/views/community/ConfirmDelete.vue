<script setup>
import { nextTick, ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import { useSubmit } from '@/composables/useSubmit'

const props = defineProps({
  // 무엇을 지우는지. 예: 글, 댓글
  target: { type: String, required: true },
  remove: { type: Function, required: true },
  small: { type: Boolean, default: false },
})

const isConfirming = ref(false)
const cancelButton = ref(null)
const openButton = ref(null)
const { isPending, message, submit } = useSubmit(() => props.remove())

async function open() {
  isConfirming.value = true
  await nextTick()
  cancelButton.value.focus()
}

async function cancel() {
  isConfirming.value = false
  await nextTick()
  openButton.value.focus()
}
</script>

<template>
  <button v-if="!isConfirming" ref="openButton" class="btn" :class="{ 'btn--small': small }" type="button" @click="open">
    <AppIcon name="trash" :size="small ? 18 : 20" />{{ target }} 삭제
  </button>
  <div v-else class="stack confirm" role="group" :aria-label="`${target} 삭제 확인`">
    <p class="lines">
      <span>이 {{ target }}을 삭제할까요? </span>
      <span>삭제하면 되돌릴 수 없습니다. </span>
    </p>
    <ErrorText v-if="message">{{ message }}</ErrorText>
    <div class="actions actions--end">
      <button ref="cancelButton" class="btn" type="button" :disabled="isPending" @click="cancel">취소</button>
      <button class="btn btn--danger" type="button" :disabled="isPending" @click="submit()">
        {{ isPending ? '삭제 중…' : '삭제하기' }}
      </button>
    </div>
  </div>
</template>

<style scoped>
/* 다른 버튼과 같은 줄에 있어도 확인할 때는 한 줄을 다 쓴다. */
.confirm {
  flex: 1 0 100%;
}
</style>
