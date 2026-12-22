<script setup>
import { nextTick, ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import { useSubmit } from '@/composables/useSubmit'

const props = defineProps({
  // 무엇을 지우는지. 예: 글, 댓글
  target: { type: String, required: true },
  remove: { type: Function, required: true },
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
  <button v-if="!isConfirming" ref="openButton" class="btn" type="button" @click="open">
    <AppIcon name="trash" />{{ target }} 삭제
  </button>
  <div v-else class="stack" role="group" :aria-label="`${target} 삭제 확인`">
    <p>이 {{ target }}을 삭제할까요? 되돌릴 수 없습니다.</p>
    <ErrorText v-if="message">{{ message }}</ErrorText>
    <div class="actions">
      <button ref="cancelButton" class="btn" type="button" :disabled="isPending" @click="cancel">취소</button>
      <button class="btn" type="button" :disabled="isPending" @click="submit()">
        {{ isPending ? '삭제 중…' : '삭제하기' }}
      </button>
    </div>
  </div>
</template>
