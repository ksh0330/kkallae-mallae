<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { deletePost, getPost, setLike } from '@/api/community'
import { parseApiError } from '@/api/errors'
import AppIcon from '@/components/AppIcon.vue'
import BackLink from '@/components/BackLink.vue'
import ErrorText from '@/components/ErrorText.vue'
import ExternalLink from '@/components/ExternalLink.vue'
import { useSubmit } from '@/composables/useSubmit'
import { useAuthStore } from '@/stores/auth'
import { formatDateTime } from '@/views/projects/format'
import { platformLabels } from '@/views/projects/platforms'
import ConfirmDelete from './ConfirmDelete.vue'
import { outcomeLabel } from './outcomes'
import PostComments from './PostComments.vue'

const props = defineProps({
  postId: { type: String, required: true },
})

const route = useRoute()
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
    errorMessage.value = isMissing.value ? '글이 없거나 삭제되었습니다.' : parsed.message
  } finally {
    if (current === latestLoad) isLoading.value = false
  }
}

const like = useSubmit(async () => {
  const target = post.value
  const { data } = await setLike(target.id, !target.is_liked)
  Object.assign(target, data)
})

async function remove() {
  const { id } = post.value
  await deletePost(id)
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

    <p v-if="isLoading" class="state" role="status">글을 불러오는 중…</p>
    <div v-else-if="errorMessage" class="state state--error stack" role="alert">
      <p>{{ errorMessage }}</p>
      <button v-if="!isMissing" class="btn" type="button" @click="load">다시 시도</button>
    </div>

    <template v-else>
      <h1 class="h1">{{ post.title }}</h1>
      <p class="small muted">
        {{ post.author.username }} · {{ formatDateTime(post.created_at) }}
        <template v-if="isEdited"> · {{ formatDateTime(post.updated_at) }} 수정</template>
      </p>

      <dl v-if="post.package || post.vulnerability || post.platform || post.python_version || post.outcome" class="facts">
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

      <p class="body">{{ post.body }}</p>
      <p class="small muted">작성자의 경험이며 안전이나 호환성을 보장하지 않습니다.</p>

      <div class="actions">
        <button
          v-if="authStore.isAuthenticated"
          class="btn"
          type="button"
          :aria-pressed="post.is_liked"
          :disabled="like.isPending.value"
          @click="like.submit()"
        >
          <AppIcon name="heart" :filled="post.is_liked" />
          {{ post.is_liked ? '좋아요 취소' : '좋아요' }} {{ post.like_count }}
        </button>
        <RouterLink v-else class="btn" :to="{ name: 'login', query: { redirect: route.fullPath } }">
          <AppIcon name="heart" />로그인하고 좋아요 {{ post.like_count }}
        </RouterLink>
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

      <PostComments :key="post.id" :post="post" />
    </template>
  </article>
</template>

<style scoped>
.body {
  white-space: pre-wrap;
}
</style>
