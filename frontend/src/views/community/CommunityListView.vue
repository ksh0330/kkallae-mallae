<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { listPosts } from '@/api/community'
import { parseApiError } from '@/api/errors'
import FormField from '@/components/FormField.vue'
import { formatDateTime } from '@/views/projects/format'
import { describePost } from './outcomes'

const route = useRoute()
const router = useRouter()

const single = (value) => (typeof value === 'string' ? value : '')
const packageName = computed(() => single(route.query.package))
const page = computed(() => Math.max(1, Number.parseInt(single(route.query.page), 10) || 1))

const posts = ref([])
const count = ref(0)
const hasNext = ref(false)
const isLoading = ref(true)
const errorMessage = ref('')
const filter = ref('')
let latestLoad = 0

async function load() {
  const current = ++latestLoad
  isLoading.value = true
  errorMessage.value = ''
  filter.value = packageName.value
  try {
    const { data } = await listPosts({ package: packageName.value || undefined, page: page.value })
    if (current !== latestLoad) return
    posts.value = data.results
    count.value = data.count
    hasNext.value = Boolean(data.next)
  } catch (error) {
    if (current !== latestLoad) return
    const parsed = parseApiError(error)
    // 글이 지워져 없어진 페이지이면 첫 페이지를 보여준다.
    if (parsed.status === 404 && page.value > 1) {
      router.replace(pageLink(1))
      return
    }
    errorMessage.value = parsed.message
  } finally {
    if (current === latestLoad) isLoading.value = false
  }
}

function pageLink(number, name = packageName.value) {
  return {
    name: 'community-list',
    query: { ...(name && { package: name }), ...(number > 1 && { page: number }) },
  }
}

watch([packageName, page], load, { immediate: true })
</script>

<template>
  <section class="stack">
    <h1 class="h1">커뮤니티</h1>
    <p class="muted">패키지를 설치하거나 취약점에 대응한 경험을 나눕니다. 글의 내용은 검증된 판정이 아닙니다.</p>
    <p>
      <RouterLink
        class="btn btn--main"
        :to="{ name: 'community-new', query: packageName ? { package: packageName } : {} }"
      >
        글쓰기
      </RouterLink>
    </p>

    <form class="form-row" role="search" @submit.prevent="router.push(pageLink(1, filter.trim()))">
      <FormField v-model="filter" label="패키지 이름" name="package" autocapitalize="none" spellcheck="false" />
      <button class="btn" type="submit">찾기</button>
    </form>
    <p v-if="packageName">
      <strong>{{ packageName }}</strong> 글만 보고 있습니다.
      <RouterLink :to="pageLink(1, '')">전체 보기</RouterLink>
    </p>

    <p v-if="isLoading" class="state" role="status">글을 불러오는 중…</p>
    <div v-else-if="errorMessage" class="state state--error stack" role="alert">
      <p>{{ errorMessage }}</p>
      <button class="btn" type="button" @click="load">다시 시도</button>
    </div>
    <p v-else-if="!posts.length" class="state">
      {{ packageName ? '이 패키지에 대한 글이 없습니다. 이름이 정확한지 확인하세요.' : '아직 글이 없습니다.' }}
    </p>
    <template v-else>
      <p class="small muted">글 {{ count }}개</p>
      <ul>
        <li v-for="post in posts" :key="post.id" class="reason">
          <RouterLink class="title" :to="{ name: 'community-post', params: { postId: post.id } }">
            {{ post.title }}
          </RouterLink>
          <span v-if="describePost(post)">{{ describePost(post) }}</span>
          <span class="small muted">
            {{ post.author.username }} · {{ formatDateTime(post.created_at) }} · 댓글 {{ post.comment_count }} ·
            좋아요 {{ post.like_count }}
          </span>
        </li>
      </ul>
      <nav v-if="page > 1 || hasNext" class="actions" aria-label="글 목록 페이지">
        <RouterLink v-if="page > 1" class="btn" :to="pageLink(page - 1)">이전</RouterLink>
        <RouterLink v-if="hasNext" class="btn" :to="pageLink(page + 1)">다음</RouterLink>
      </nav>
    </template>
  </section>
</template>

<style scoped>
.title {
  font-weight: 600;
  padding-block: 8px;
}
</style>
