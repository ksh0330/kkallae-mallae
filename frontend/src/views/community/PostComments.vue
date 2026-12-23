<script setup>
import { ref } from 'vue'
import { addComment, deleteComment } from '@/api/community'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import LoginDialog from '@/components/LoginDialog.vue'
import { useSubmit } from '@/composables/useSubmit'
import { showToast } from '@/composables/useToast'
import { useAuthStore } from '@/stores/auth'
import { formatDateTime } from '@/views/projects/format'
import ConfirmDelete from '@/components/ConfirmDelete.vue'

// 댓글 옆에는 "12.23 14:30"처럼 짧게 적는다.
const formatShort = (value) => {
  const date = new Date(value)
  const two = (number) => String(number).padStart(2, '0')
  return `${two(date.getMonth() + 1)}.${two(date.getDate())} ${two(date.getHours())}:${two(date.getMinutes())}`
}

const props = defineProps({
  post: { type: Object, required: true },
})

const authStore = useAuthStore()
const comments = ref([...props.post.comments])
const body = ref('')
const loginDialog = ref(null)
const { isPending, message, fields, submit } = useSubmit(async () => {
  const { data } = await addComment(props.post.id, body.value)
  comments.value.push(data)
  body.value = ''
  showToast('댓글을 등록했습니다.')
})

async function remove(id) {
  await deleteComment(props.post.id, id)
  showToast('댓글을 삭제했습니다.')
  comments.value = comments.value.filter((comment) => comment.id !== id)
}
</script>

<template>
  <section class="section stack">
    <h2 class="h2 heading"><AppIcon name="comment" :size="18" label="댓글" />{{ comments.length }}</h2>
    <p v-if="!comments.length" class="small muted">아직 댓글이 없습니다.</p>
    <ul v-else class="comments">
      <li v-for="comment in comments" :key="comment.id" class="comment">
        <strong class="comment__author">{{ comment.author.username }}</strong>
        <p class="comment__body">{{ comment.body }}</p>
        <time class="comment__date muted" :datetime="comment.created_at" :title="formatDateTime(comment.created_at)">{{ formatShort(comment.created_at) }}</time>
        <span class="comment__delete">
          <ConfirmDelete v-if="authStore.user?.id === comment.author.id" small icon-only target="댓글" :remove="() => remove(comment.id)" />
        </span>
      </li>
    </ul>

    <form v-if="authStore.isAuthenticated" class="stack" @submit.prevent="submit()">
      <FormField
        v-model="body"
        label="댓글 쓰기"
        counter
        name="body"
        rows="3"
        maxlength="2000"
        multiline
        required
        :errors="fields.body"
      />
      <ErrorText v-if="message">{{ message }}</ErrorText>
      <div class="actions actions--end">
        <button class="btn btn--main" type="submit" :disabled="isPending">
          <span v-if="isPending" class="spinner" aria-hidden="true" />{{ isPending ? '등록하는 중' : '등록' }}
        </button>
      </div>
    </form>
    <template v-else>
      <button class="btn" type="button" @click="loginDialog.open()"><AppIcon name="edit" />댓글 쓰기</button>
      <LoginDialog ref="loginDialog" text="댓글은 로그인하면 쓸 수 있습니다." />
    </template>
  </section>
</template>

<style scoped>
.heading { display: flex; align-items: center; gap: 6px; font-size: var(--fs-body); }
.comments { border-top: 2px solid var(--brand); font-size: var(--fs-small); }
/* 좁으면 이름과 날짜가 윗줄, 내용이 아랫줄. 넓으면 이름, 내용, 날짜를 한 줄에 둔다. */
.comment { display: grid; grid-template-columns: minmax(0, 1fr) auto 32px; grid-template-areas: 'author date delete' 'body body body'; align-items: center; column-gap: 8px; padding: 6px 4px; border-bottom: 1px solid var(--line); }
.comment__author { grid-area: author; overflow-wrap: anywhere; }
.comment__body { grid-area: body; white-space: pre-wrap; overflow-wrap: anywhere; }
.comment__date { grid-area: date; font-variant-numeric: tabular-nums; white-space: nowrap; }
.comment__delete { grid-area: delete; min-height: 32px; }
@media (min-width: 768px) {
  .comment { grid-template-columns: 11em minmax(0, 1fr) auto 32px; grid-template-areas: 'author body date delete'; }
}
</style>
