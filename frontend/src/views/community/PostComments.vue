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
    <h2 class="h2 heading"><AppIcon name="comment" />댓글 {{ comments.length }}</h2>
    <p v-if="!comments.length" class="muted">아직 댓글이 없습니다.</p>
    <ul v-else class="comments">
      <li v-for="comment in comments" :key="comment.id" class="comment">
        <strong class="comment__author" :title="comment.author.username">{{ comment.author.username }}</strong>
        <div class="comment__text">
          <p class="body">{{ comment.body }}</p>
          <span class="small muted">{{ formatDateTime(comment.created_at) }}</span>
        </div>
        <ConfirmDelete v-if="authStore.user?.id === comment.author.id" small icon-only target="댓글" :remove="() => remove(comment.id)" />
      </li>
    </ul>

    <form v-if="authStore.isAuthenticated" class="stack" @submit.prevent="submit()">
      <FormField
        v-model="body"
        label="댓글 쓰기"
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
          <span v-if="isPending" class="spinner" aria-hidden="true" />{{ isPending ? '등록하는 중' : '댓글 등록' }}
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
.heading {
  display: flex;
  align-items: center;
  gap: 8px;
}

.comments { border-top: 1px solid var(--line); }
.comment { display: grid; grid-template-columns: 80px minmax(0, 1fr) auto; align-items: center; gap: 10px; padding: 7px 4px; border-bottom: 1px solid var(--line); }
.comment__author { overflow: hidden; font-size: var(--fs-small); text-overflow: ellipsis; white-space: nowrap; }

.body {
  white-space: pre-wrap;
}
</style>
