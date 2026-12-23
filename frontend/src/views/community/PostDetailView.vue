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
import PostBody from './PostBody.vue'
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
      <header class="head">
        <h1 class="h1">{{ post.title }}</h1>
        <ul class="meta" aria-label="글 정보">
          <li><strong>{{ post.author.username }}</strong></li>
          <li :title="isEdited ? `수정 ${formatDateTime(post.updated_at)}` : undefined">
            <time :datetime="post.created_at">{{ formatDateTime(post.created_at) }}</time><template v-if="isEdited"> (수정됨)</template>
          </li>
          <li v-if="post.view_count != null"><AppIcon name="eye" :size="16" label="조회" />{{ post.view_count }}</li>
        </ul>
        <ul v-if="post.outcome || post.package || post.vulnerability || post.platforms.length || post.python_version" class="info-tags" aria-label="말머리와 환경">
          <li v-if="post.outcome" class="info-tag">{{ outcomeLabel(post.outcome) }}</li>
          <li v-if="post.package" class="info-tag">
            <RouterLink :to="{ name: 'package-detail', params: { name: post.package.normalized_name } }">{{ post.package.name }}</RouterLink>
            {{ post.package_version }}
          </li>
          <li v-if="post.vulnerability" class="info-tag">
            <ExternalLink :href="`https://osv.dev/vulnerability/${encodeURIComponent(post.vulnerability)}`">{{ post.vulnerability }}</ExternalLink>
          </li>
          <li v-if="post.platforms.length" class="info-tag">{{ platformLabels(post.platforms) }}</li>
          <li v-if="post.python_version" class="info-tag">Python {{ post.python_version }}</li>
        </ul>
      </header>

      <PostBody class="body" :body="post.body" />

      <div class="tools">
        <button
          class="tool like"
          type="button"
          :aria-label="`좋아요 ${post.like_count}개`"
          :aria-pressed="post.is_liked"
          :disabled="like.isPending.value"
          @click="authStore.isAuthenticated ? like.submit() : loginDialog.open()"
        >
          <AppIcon name="heart" :size="24" :filled="post.is_liked" />{{ post.like_count }}
        </button>
        <div v-if="isAuthor" class="tools__mine">
          <RouterLink class="btn btn--icon btn--small btn--text edit" aria-label="글 수정" title="글 수정" :to="{ name: 'community-edit', params: { postId: post.id } }">
            <AppIcon name="edit" :size="18" />
          </RouterLink>
          <ConfirmDelete small icon-only target="글" :remove="remove" />
        </div>
      </div>
      <ErrorText v-if="like.message.value">{{ like.message.value }}</ErrorText>
      <LoginDialog ref="loginDialog" text="좋아요는 로그인하면 누를 수 있습니다." />

      <PostComments :key="post.id" :post="post" />
    </template>
  </article>
</template>

<style scoped>
/* 글은 한 줄이 너무 길어지지 않게 읽기 좋은 폭으로 둔다. */
article { width: 100%; max-width: 880px; margin-inline: auto; }
.head { display: grid; gap: 8px; padding-bottom: 14px; border-bottom: 1px solid var(--line-strong); }
.meta { display: flex; flex-wrap: wrap; align-items: center; color: var(--ink-2); font-size: var(--fs-small); }
.meta li { display: inline-flex; align-items: center; gap: 4px; }
.meta li + li::before { content: ''; width: 1px; height: 0.9em; margin: 0 10px 0 6px; background: var(--line-strong); }
.meta strong { color: var(--ink); }
.body { align-content: start; min-height: 6em; padding-block: 8px; }
.tools { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 4px; padding-block: 8px; }
.tools__mine { display: flex; justify-content: flex-end; gap: 4px; }
.tool { display: inline-flex; align-items: center; gap: 6px; min-height: 40px; grid-column: 2; padding: 0 12px; border: 0; background: none; color: var(--ink-2); font: 600 var(--fs-body) / 1 var(--font-sans); cursor: pointer; }
.tool:hover { color: var(--ink); }
.like[aria-pressed='true'] { color: var(--block); }
.edit { color: var(--ink-2); }
</style>
