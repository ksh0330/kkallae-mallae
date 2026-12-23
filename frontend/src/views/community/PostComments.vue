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
    <ul v-else>
      <li v-for="comment in comments" :key="comment.id" class="reason">
        <div class="comment__head">
          <span class="small muted">{{ comment.author.username }} · {{ formatDateTime(comment.created_at) }}</span>
          <ConfirmDelete v-if="authStore.user?.id === comment.author.id" small icon-only target="댓글" :remove="() => remove(comment.id)" />
        </div>
        <p class="body">{{ comment.body }}</p>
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

.comment__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  min-height: 44px;
}

.body {
  white-space: pre-wrap;
}
</style>
