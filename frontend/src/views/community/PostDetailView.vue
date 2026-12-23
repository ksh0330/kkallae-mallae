<script setup>
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { deletePost, getPost, setLike } from '@/api/community'
import { parseApiError } from '@/api/errors'
import AppIcon from '@/components/AppIcon.vue'
import AppSkeleton from '@/components/AppSkeleton.vue'
import BackLink from '@/components/BackLink.vue'
import ErrorText from '@/components/ErrorText.vue'
import ExternalLink from '@/components/ExternalLink.vue'
import LoginDialog from '@/components/LoginDialog.vue'
import { useSubmit } from '@/composables/useSubmit'
import { showToast } from '@/composables/useToast'
import { useAuthStore } from '@/stores/auth'
import { formatDateTime } from '@/views/projects/format'
import { platformLabels } from '@/views/projects/platforms'
import ConfirmDelete from '@/components/ConfirmDelete.vue'
import { outcomeLabel } from './outcomes'
import PostComments from './PostComments.vue'

const props = defineProps({
  postId: { type: String, required: true },
})

const router = useRouter()
const authStore = useAuthStore()
const post = ref(null)
const isLoading = ref(true)
const errorMessage = ref('')
const isMissing = ref(false)
const isAuthor = computed(() => Boolean(authStore.user) && post.value?.author.id === authStore.user.id)
const isEdited = computed(
  () => new Date(post.value.updated_at) - new Date(post.value.created_at) > 1000,
)
let latestLoad = 0

async function load() {
  const current = ++latestLoad
  isLoading.value = true
  isMissing.value = false
  errorMessage.value = ''
  post.value = null
  try {
    const { data } = await getPost(props.postId)
    if (current === latestLoad) post.value = data
  } catch (error) {
    if (current !== latestLoad) return
    const parsed = parseApiError(error)
    isMissing.value = parsed.status === 404
    errorMessage.value = isMissing.value ? '없거나 삭제된 글입니다.' : parsed.message
  } finally {
    if (current === latestLoad) isLoading.value = false
  }
}

const loginDialog = ref(null)
const like = useSubmit(async () => {
  const target = post.value
  const { data } = await setLike(target.id, !target.is_liked)
  Object.assign(target, data)
  showToast(target.is_liked ? '좋아요를 눌렀습니다.' : '좋아요를 취소했습니다.')
})

async function remove() {
  const { id } = post.value
  await deletePost(id)
  showToast('글을 삭제했습니다.')
  // 응답 전에 다른 화면으로 이동했으면 그대로 둔다.
  if (router.currentRoute.value.params.postId === String(id)) {
    await router.replace({ name: 'community-list' })
  }
}

watch(() => props.postId, load, { immediate: true })
</script>

<template>
  <article class="stack">
    <BackLink :to="{ name: 'community-list' }">커뮤니티 목록</BackLink>

    <AppSkeleton v-if="isLoading" kind="article" />
    <div v-else-if="errorMessage" class="state state--error stack" role="alert">
      <p>{{ errorMessage }}</p>
      <button v-if="!isMissing" class="btn" type="button" @click="load">다시 시도</button>
    </div>

    <template v-else>
      <h1 class="h1">{{ post.title }}</h1>
      <div class="split">
        <aside class="side panel" aria-label="글 정보">
          <dl class="facts">
            <dt>작성자</dt>
            <dd>{{ post.author.username }}</dd>
            <dt>작성일</dt>
            <dd>{{ formatDateTime(post.created_at) }}</dd>
            <template v-if="isEdited">
              <dt>수정일</dt>
              <dd>{{ formatDateTime(post.updated_at) }}</dd>
            </template>
            <template v-if="post.view_count != null">
              <dt>조회</dt>
              <dd>{{ post.view_count }}</dd>
            </template>
            <template v-if="post.outcome">
              <dt>결과</dt>
              <dd>{{ outcomeLabel(post.outcome) }}</dd>
            </template>
            <template v-if="post.package">
              <dt>패키지</dt>
              <dd>
                <RouterLink :to="{ name: 'package-detail', params: { name: post.package.normalized_name } }">
                  {{ post.package.name }}</RouterLink>
                {{ post.package_version }}
              </dd>
            </template>
            <template v-if="post.vulnerability">
              <dt>취약점</dt>
              <dd>
                <ExternalLink :href="`https://osv.dev/vulnerability/${encodeURIComponent(post.vulnerability)}`">{{
                  post.vulnerability
                }}</ExternalLink>
              </dd>
            </template>
            <template v-if="post.platform">
              <dt>운영체제</dt>
              <dd>{{ platformLabels([post.platform]) }}</dd>
            </template>
            <template v-if="post.python_version">
              <dt>Python</dt>
              <dd>{{ post.python_version }}</dd>
            </template>
          </dl>
        </aside>
        <div class="stack main">
          <p class="body">{{ post.body }}</p>
          <p class="small muted">작성자의 경험이며 안전이나 호환성을 보장하지 않습니다.</p>

          <div class="actions">
            <button
              class="btn like"
              type="button"
              :aria-label="`좋아요 ${post.like_count}개`"
              :aria-pressed="post.is_liked"
              :disabled="like.isPending.value"
              @click="authStore.isAuthenticated ? like.submit() : loginDialog.open()"
            >
              <AppIcon name="heart" :filled="post.is_liked" />{{ post.like_count }}
            </button>
            <RouterLink
              v-if="isAuthor"
              class="btn"
              :to="{ name: 'community-edit', params: { postId: post.id } }"
            >
              <AppIcon name="edit" />수정
            </RouterLink>
            <ConfirmDelete v-if="isAuthor" target="글" :remove="remove" />
          </div>
          <ErrorText v-if="like.message.value">{{ like.message.value }}</ErrorText>

          <LoginDialog ref="loginDialog" text="좋아요는 로그인하면 누를 수 있습니다." />
        </div>
        <PostComments :key="post.id" :post="post" />
      </div>
    </template>
  </article>
</template>

<style scoped>
.main {
  padding-bottom: 28px;
}

.body {
  white-space: pre-wrap;
}
.actions > .like {
  min-width: 0;
}

.like[aria-pressed='true'] {
  border-color: var(--block);
}

.like[aria-pressed='true'] .app-icon {
  color: var(--block);
}

/* 응답을 기다리는 짧은 동안 색이 바뀌어 깜빡이지 않게 한다. */
.like:disabled {
  border-color: var(--line-strong);
  background: var(--ground);
  color: var(--ink);
}
</style>
