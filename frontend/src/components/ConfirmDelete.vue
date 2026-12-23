<script setup>
import { ref } from 'vue'
import AppDialog from '@/components/AppDialog.vue'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import { useSubmit } from '@/composables/useSubmit'

const props = defineProps({
  // 무엇을 지우는지. 예: 글, 댓글
  target: { type: String, required: true },
  // 여는 버튼의 글자. 비우면 "글 삭제"처럼 대상을 붙인다.
  label: { type: String, default: '' },
  remove: { type: Function, required: true },
  small: { type: Boolean, default: false },
  // 글자 없이 휴지통만 보인다. 이름은 화면 낭독기와 마우스 설명으로 남는다.
  iconOnly: { type: Boolean, default: false },
})

const dialog = ref(null)
const { isPending, message, submit } = useSubmit(() => props.remove())
</script>

<template>
  <button
    class="btn"
    :class="{ 'btn--small': small, 'btn--icon': iconOnly, 'btn--danger': !iconOnly, trash: iconOnly }"
    type="button"
    :aria-label="iconOnly ? `${target} 삭제` : undefined"
    :title="iconOnly ? `${target} 삭제` : undefined"
    @click="dialog.open()"
  >
    <AppIcon name="trash" :size="small ? 18 : 20" /><template v-if="!iconOnly">{{ label || `${target} 삭제` }}</template>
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
        <span v-if="isPending" class="spinner" aria-hidden="true" />{{ isPending ? '삭제하는 중' : '삭제' }}
      </button>
    </div>
  </AppDialog>
</template>

<style scoped>
/* 댓글처럼 줄이 많은 곳의 휴지통은 배경 없이 두고, 올리면 빨갛게 */
.trash { background: none; color: #8c959f; }
.trash:hover { background: var(--block-bg); color: var(--block); }
</style>
