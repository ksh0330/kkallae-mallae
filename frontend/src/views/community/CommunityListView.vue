<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { listPosts } from '@/api/community'
import { parseApiError } from '@/api/errors'
import AppIcon from '@/components/AppIcon.vue'
import AppPagination from '@/components/AppPagination.vue'
import AppSkeleton from '@/components/AppSkeleton.vue'
import FormField from '@/components/FormField.vue'
import LoginDialog from '@/components/LoginDialog.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import { useAuthStore } from '@/stores/auth'
import { formatDateTime } from '@/views/projects/format'
import { postTags } from './outcomes'

const SORTS = [
  { value: 'relevance', label: '관련도 높은 순' },
  { value: 'latest', label: '최신순' },
  { value: 'likes', label: '좋아요 많은 순' },
  { value: 'comments', label: '댓글 많은 순' },
]
// 서버의 PostPagination.page_size와 같다.
const PAGE_SIZE = 20

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const loginDialog = ref(null)

const single = (value) => (typeof value === 'string' ? value : '')
const packageName = computed(() => single(route.query.package))
const writeLink = computed(() => ({ name: 'community-new', query: packageName.value ? { package: packageName.value } : {} }))
const query = computed(() => single(route.query.q).trim())
// 관련도는 검색어가 있을 때만 뜻이 있다. 고르지 않았으면 서버의 기본 순서와 같다.
const sorts = computed(() => (query.value ? SORTS : SORTS.slice(1)))
const defaultSort = computed(() => sorts.value[0].value)
const sort = computed(() =>
  sorts.value.some(({ value }) => value === route.query.sort) ? route.query.sort : defaultSort.value,
)
const page = computed(() => Math.max(1, Number.parseInt(single(route.query.page), 10) || 1))

const posts = ref([])
const count = ref(0)
const totalPages = computed(() => Math.ceil(count.value / PAGE_SIZE))
const isLoading = ref(true)
const errorMessage = ref('')
const text = ref('')
let latestLoad = 0

const emptyMessage = computed(() => {
  if (query.value) return `'${query.value}'에 맞는 글이 없습니다. 단어를 줄이거나 다른 말로 찾아보세요.`
  if (packageName.value) return '이 패키지를 다룬 글이 없습니다. 이름이 정확한지 확인하세요.'
  return '아직 글이 없습니다.'
})

async function load() {
  const current = ++latestLoad
  isLoading.value = true
  errorMessage.value = ''
  text.value = query.value
  try {
    const { data } = await listPosts({
      q: query.value || undefined,
      package: packageName.value || undefined,
      sort: sort.value,
      page: page.value,
    })
    if (current !== latestLoad) return
    posts.value = data.results
    count.value = data.count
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

function pageLink(number, { q = query.value, name = packageName.value, by = sort.value } = {}) {
  return {
    name: 'community-list',
    query: {
      ...(q && { q }),
      ...(name && { package: name }),
      ...(by !== defaultSort.value && { sort: by }),
      ...(number > 1 && { page: number }),
    },
  }
}

watch([query, packageName, sort, page], load, { immediate: true })
</script>

<template>
  <section class="stack">
    <div class="page-head">
      <h1 class="h1">커뮤니티</h1>
      <RouterLink v-if="authStore.isAuthenticated" class="btn btn--main" :to="writeLink">
        <AppIcon name="edit" />글쓰기
      </RouterLink>
      <button v-else class="btn btn--main" type="button" @click="loginDialog.open()"><AppIcon name="edit" />글쓰기</button>
    </div>
    <LoginDialog ref="loginDialog" text="글은 로그인하면 쓸 수 있습니다." :to="router.resolve(writeLink).fullPath" />
    <p class="lines muted">
      <span>패키지를 설치하고 취약점에 대응한 경험을 나눕니다. </span>
      <span>작성자의 경험이며 검증된 판정은 아닙니다. </span>
    </p>

    <form class="form-row" role="search" @submit.prevent="router.push(pageLink(1, { q: text.trim() }))">
      <FormField
        v-model="text"
        label="검색어"
        name="q"
        type="search"
        maxlength="100"
        placeholder="예: requests 설치 오류"
        autocomplete="off"
        autocapitalize="none"
        spellcheck="false"
      />
      <button class="btn" type="submit"><AppIcon name="search" />검색</button>
    </form>
    <p v-if="packageName">
      <strong>{{ packageName }}</strong> 글만 보고 있습니다.
      <RouterLink :to="pageLink(1, { name: '' })">모든 패키지의 글 보기</RouterLink>
    </p>

    <AppSkeleton v-if="isLoading && !posts.length" kind="posts" :rows="5" />
    <div v-else-if="errorMessage" class="state state--error stack" role="alert">
      <p>{{ errorMessage }}</p>
      <button class="btn" type="button" @click="load">다시 시도</button>
    </div>
    <div v-else-if="!posts.length" class="state stack">
      <p><SentenceLines :text="emptyMessage" /></p>
      <RouterLink v-if="query || packageName" class="btn" :to="{ name: 'community-list' }">모든 글 보기</RouterLink>
    </div>
    <template v-else>
      <div class="page-head">
        <p class="small muted" role="status">{{ query ? `검색 결과 ${count}개` : `글 ${count}개` }}</p>
        <label class="sort small">
          정렬
          <select class="input" :value="sort" @change="router.push(pageLink(1, { by: $event.target.value }))">
            <option v-for="option in sorts" :key="option.value" :value="option.value">{{ option.label }}</option>
          </select>
        </label>
      </div>
      <ul :aria-busy="isLoading">
        <li v-for="post in posts" :key="post.id" class="reason post">
          <RouterLink class="title" :to="{ name: 'community-post', params: { postId: post.id } }">
            {{ post.title }}
          </RouterLink>
          <ul v-if="postTags(post).length" class="info-tags">
            <li v-for="tag in postTags(post)" :key="tag.text" class="info-tag">
              <AppIcon v-if="tag.icon" :name="tag.icon" :size="16" />{{ tag.text }}
            </li>
          </ul>
          <span class="small muted meta">
            <span>{{ post.author.username }} · {{ formatDateTime(post.created_at) }}</span>
            <span class="counts">
              <span class="count"><AppIcon name="comment" :size="16" label="댓글" />{{ post.comment_count }}</span>
              <span class="count"><AppIcon name="heart" :size="16" label="좋아요" />{{ post.like_count }}</span>
            </span>
          </span>
        </li>
      </ul>
      <AppPagination :page="page" :total-pages="totalPages" :to="(number) => pageLink(number)" label="글 목록 페이지" />
    </template>
  </section>
</template>

<style scoped>
.sort {
  display: flex;
  align-items: center;
  gap: 12px;
  font-weight: 600;
  white-space: nowrap;
}

.title {
  font-size: max(var(--fs-body), var(--fs-lead) - 1px);
  font-weight: 600;
  padding-block: 8px;
}

.meta,
.counts {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 12px;
}

/* 넓은 화면에서는 쓴 사람과 날짜를 오른쪽 끝에 두어 줄 전체를 쓴다. */
@media (min-width: 1012px) {
  .post {
    grid-template-columns: minmax(0, 1fr) auto;
    column-gap: 48px;
  }

  .post > :not(.meta) {
    grid-column: 1;
  }

  .post > .title {
    justify-self: start;
  }

  .post > .meta {
    grid-area: 1 / 2 / span 2;
    flex-direction: column;
    align-items: flex-end;
    align-self: center;
  }
}

.count {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
</style>
