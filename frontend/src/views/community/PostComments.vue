<script setup>
import { computed, nextTick, ref } from 'vue'
import { addComment, deleteComment, updateComment } from '@/api/community'
import AppIcon from '@/components/AppIcon.vue'
import LoginDialog from '@/components/LoginDialog.vue'
import { showToast } from '@/composables/useToast'
import { useAuthStore } from '@/stores/auth'
import { formatDateTime } from '@/views/projects/format'
import ConfirmDelete from '@/components/ConfirmDelete.vue'
import CommentForm from './CommentForm.vue'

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
const count = computed(() => comments.value.filter((comment) => !comment.is_deleted).length)
const repliesOf = (id) => comments.value.filter((comment) => comment.parent === id)
// 댓글마다 바로 아래에 답글을 붙인다.
const rows = computed(() => comments.value.filter((comment) => !comment.parent).flatMap((comment) => [comment, ...repliesOf(comment.id)]))
const isMine = (comment) => !comment.is_deleted && authStore.user?.id === comment.author.id

const loginDialog = ref(null)
// 열어 둔 입력란. 한 번에 하나만 연다. mode는 'reply' 또는 'edit'
const opened = ref(null)
const isOpen = (comment, mode) => opened.value?.id === comment.id && opened.value.mode === mode

function open(comment, mode) {
  if (!authStore.isAuthenticated) loginDialog.value.open()
  else opened.value = { id: comment.id, mode }
}

async function close() {
  const { id, mode } = opened.value
  opened.value = null
  // 입력란을 열었던 버튼으로 돌아간다.
  await nextTick()
  document.getElementById(`comment-${id}-${mode}`)?.focus()
}

async function add(body, parent) {
  const { data } = await addComment(props.post.id, body, parent?.id)
  comments.value.push(data)
  if (parent) close()
  showToast(parent ? '답글을 등록했습니다.' : '댓글을 등록했습니다.')
}

async function edit(comment, body) {
  const { data } = await updateComment(props.post.id, comment.id, body)
  Object.assign(comment, data)
  close()
  showToast('저장했습니다.')
}

async function remove(comment) {
  await deleteComment(props.post.id, comment.id)
  showToast(`${comment.parent ? '답글' : '댓글'}을 삭제했습니다.`)
  if (opened.value?.id === comment.id) opened.value = null
  // 답글이 있으면 서버도 자리를 남긴다.
  if (repliesOf(comment.id).length) {
    Object.assign(comment, { is_deleted: true, is_edited: false, body: '삭제된 댓글입니다', author: { id: null, username: '' } })
    return
  }
  // 지워진 댓글은 마지막 답글이 없어지면 함께 사라진다.
  const isGone = ({ id, is_deleted: isDeleted }) => id === comment.id || (isDeleted && id === comment.parent && repliesOf(id).length === 1)
  comments.value = comments.value.filter((row) => !isGone(row))
}
</script>

<template>
  <section class="section stack">
    <h2 class="h2 heading"><AppIcon name="comment" :size="18" label="댓글" />{{ count }}</h2>
    <p v-if="!rows.length" class="small muted">아직 댓글이 없습니다.</p>
    <ul v-else class="comments">
      <li v-for="comment in rows" :key="comment.id" class="comment" :class="{ 'comment--reply': comment.parent }">
        <span v-if="comment.parent" class="comment__arrow" role="img" aria-label="답글">↳</span>
        <p v-if="comment.is_deleted" class="comment__gone muted">{{ comment.body }}</p>
        <template v-else>
          <strong class="comment__author">{{ comment.author.username }}</strong>
          <p v-if="!isOpen(comment, 'edit')" class="comment__body">{{ comment.body }}<span v-if="comment.is_edited" class="comment__edited muted"> (수정됨)</span></p>
          <time class="comment__date muted" :datetime="comment.created_at" :title="formatDateTime(comment.created_at)">{{ formatShort(comment.created_at) }}</time>
          <span class="comment__tools">
            <button v-if="!comment.parent" :id="`comment-${comment.id}-reply`" class="btn btn--small btn--text tool" type="button" :aria-label="`${comment.author.username} 댓글에 답글 쓰기`" @click="open(comment, 'reply')">답글</button>
            <template v-if="isMine(comment)">
              <button :id="`comment-${comment.id}-edit`" class="btn btn--icon btn--small btn--text tool" type="button" aria-label="댓글 수정" title="댓글 수정" @click="open(comment, 'edit')"><AppIcon name="edit" :size="18" /></button>
              <ConfirmDelete small icon-only :target="comment.parent ? '답글' : '댓글'" :remove="() => remove(comment)">
                <span>이 {{ comment.parent ? '답글' : '댓글' }}을 삭제할까요? </span>
                <span v-if="repliesOf(comment.id).length">답글은 그대로 남습니다. </span>
              </ConfirmDelete>
            </template>
          </span>
          <CommentForm v-if="isOpen(comment, 'edit')" class="comment__form" inline label="댓글 수정" action="저장" :initial="comment.body" :save="(body) => edit(comment, body)" @cancel="close" />
          <CommentForm v-if="isOpen(comment, 'reply')" class="comment__form" inline label="답글 쓰기" :save="(body) => add(body, comment)" @cancel="close" />
        </template>
      </li>
    </ul>

    <CommentForm v-if="authStore.isAuthenticated" label="댓글 쓰기" :save="(body) => add(body)" />
    <button v-else class="btn" type="button" @click="loginDialog.open()"><AppIcon name="edit" />댓글 쓰기</button>
    <LoginDialog ref="loginDialog" text="댓글은 로그인하면 쓸 수 있습니다." />
  </section>
</template>

<style scoped>
.heading { display: flex; align-items: center; gap: 6px; font-size: var(--fs-body); }
.comments { border-top: 2px solid var(--brand); font-size: var(--fs-small); }
/* 좁으면 이름과 날짜가 윗줄, 내용이 아랫줄. 넓으면 이름, 내용, 날짜를 한 줄에 둔다. 버튼 자리는 폭을 고정해 줄마다 날짜가 맞는다. */
.comment { --arrow: 0px; --tools: 124px; position: relative; display: grid; grid-template-columns: minmax(0, 1fr) auto auto; grid-template-areas: 'author date tools' 'body body body' 'form form form'; align-items: center; column-gap: 8px; padding: 6px 4px 6px calc(4px + var(--arrow)); border-bottom: 1px solid var(--line); }
.comment--reply { --arrow: 24px; background: #f6f8fa; }
.comment__arrow { position: absolute; top: 6px; left: 8px; color: var(--ink-2); line-height: 40px; }
.comment__author { grid-area: author; overflow-wrap: anywhere; }
.comment__body { grid-area: body; white-space: pre-wrap; overflow-wrap: anywhere; }
.comment__edited { white-space: nowrap; }
.comment__gone { grid-column: 1 / -1; line-height: 32px; }
.comment__date { grid-area: date; font-variant-numeric: tabular-nums; white-space: nowrap; }
.comment__tools { grid-area: tools; display: flex; justify-content: flex-end; min-height: 40px; }
.comment__form { grid-area: form; padding-block: 8px; }
.tool { color: var(--ink-2); }
.btn--text.tool:not(.btn--icon) { padding-inline: 8px; }
@media (min-width: 768px) {
  /* 답글을 들여써도 내용이 시작하는 위치는 같다. */
  .comment { grid-template-columns: calc(11em - var(--arrow)) minmax(0, 1fr) auto var(--tools); grid-template-areas: 'author body date tools' 'form form form form'; }
  .comment__arrow { line-height: 32px; }
  .comment__tools { min-height: 32px; }
}
</style>
