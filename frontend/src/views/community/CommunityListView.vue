<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { listPosts } from '@/api/community'
import { parseApiError } from '@/api/errors'
import AppIcon from '@/components/AppIcon.vue'
import AppPagination from '@/components/AppPagination.vue'
import AppSkeleton from '@/components/AppSkeleton.vue'
import LoginDialog from '@/components/LoginDialog.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import { useAuthStore } from '@/stores/auth'
import { formatDateTime } from '@/views/projects/format'
import { outcomeLabel, postTags } from './outcomes'

const SORTS = [
  { value: 'relevance', label: '관련도순' },
  { value: 'latest', label: '최신순' },
  { value: 'likes', label: '좋아요순' },
  { value: 'comments', label: '댓글순' },
  { value: 'views', label: '조회순' },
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
// 내 정보의 "내가 쓴 글"
const isMine = computed(() => route.query.author === 'me')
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

// 게시판처럼 오늘 글은 시각, 지난 글은 날짜만 보여 준다. 전체 시각은 마우스를 올리면 나온다.
const two = (number) => String(number).padStart(2, '0')
function shortDate(value) {
  const date = new Date(value)
  const now = new Date()
  if (date.toDateString() === now.toDateString()) return `${two(date.getHours())}:${two(date.getMinutes())}`
  const day = `${two(date.getMonth() + 1)}.${two(date.getDate())}`
  return date.getFullYear() === now.getFullYear() ? day : `${date.getFullYear()}.${day}`
}

// 서버가 조회수를 보내지 않으면 열을 만들지 않는다.
const hasViews = computed(() => posts.value.some((post) => post.view_count != null))

const titleTags = (post) => postTags({ ...post, outcome: '' })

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
      author: isMine.value ? 'me' : undefined,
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
      ...(isMine.value && { author: 'me' }),
      ...(by !== defaultSort.value && { sort: by }),
      ...(number > 1 && { page: number }),
    },
  }
}

watch([query, packageName, isMine, sort, page], load, { immediate: true })
</script>

<template>
  <section class="stack">
    <div class="page-head">
      <h1 class="h1">커뮤니티</h1>
      <RouterLink v-if="authStore.isAuthenticated" class="btn btn--main write" :to="writeLink">
        <AppIcon name="edit" />글쓰기
      </RouterLink>
      <button v-else class="btn btn--main write" type="button" @click="loginDialog.open()"><AppIcon name="edit" />글쓰기</button>
    </div>
    <LoginDialog ref="loginDialog" text="글은 로그인하면 쓸 수 있습니다." :to="router.resolve(writeLink).fullPath" />
    <div class="toolbar">
      <div class="sorts" role="group" aria-label="정렬">
        <button
          v-for="option in sorts"
          :key="option.value"
          class="sorts__item"
          type="button"
          :aria-pressed="sort === option.value"
          @click="router.push(pageLink(1, { by: option.value }))"
        >
          {{ option.label }}
        </button>
      </div>
      <form class="search" role="search" @submit.prevent="router.push(pageLink(1, { q: text.trim() }))">
        <input
          v-model="text"
          class="input"
          type="search"
          name="q"
          maxlength="100"
          aria-label="검색어"
          placeholder="예: requests 설치 오류"
          autocomplete="off"
          autocapitalize="none"
          spellcheck="false"
        />
        <button class="btn btn--main" type="submit"><AppIcon name="search" />검색</button>
      </form>
    </div>
    <p v-if="isMine">
      내가 쓴 글만 보고 있습니다.
      <RouterLink :to="{ name: 'community-list' }">모든 글 보기</RouterLink>
    </p>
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
      <p class="small muted" role="status">{{ query ? `검색 결과 ${count}개` : `글 ${count}개` }}</p>
      <div class="board" :class="{ 'board--views': hasViews }" :aria-busy="isLoading">
        <div class="board__head" aria-hidden="true">
          <span>말머리</span><span>제목</span><span>작성자</span><span>작성일</span><span v-if="hasViews">조회</span><span>좋아요</span>
        </div>
        <ul>
          <li v-for="post in posts" :key="post.id" class="row">
            <span class="row__category">{{ outcomeLabel(post.outcome) || '일반' }}</span>
            <div class="row__main">
              <RouterLink class="row__title" :to="{ name: 'community-post', params: { postId: post.id } }">
                {{ post.title }}
              </RouterLink>
              <span v-if="post.comment_count" class="row__comments">
                <AppIcon name="comment" :size="16" label="댓글" />{{ post.comment_count }}
              </span>
              <ul v-if="titleTags(post).length" class="info-tags row__tags">
                <li v-for="tag in titleTags(post)" :key="tag.text" class="info-tag">
                  <AppIcon v-if="tag.icon" :name="tag.icon" :size="16" />{{ tag.text }}
                </li>
              </ul>
            </div>
            <span class="row__author">{{ post.author.username }}</span>
            <time class="row__date" :datetime="post.created_at" :title="formatDateTime(post.created_at)">{{ shortDate(post.created_at) }}</time>
            <span v-if="hasViews" class="row__num"><AppIcon name="eye" :size="16" label="조회" />{{ post.view_count }}</span>
            <span class="row__num">
              <AppIcon name="heart" :size="16" label="좋아요" />{{ post.like_count }}
            </span>
          </li>
        </ul>
      </div>
      <AppPagination :page="page" :total-pages="totalPages" :to="(number) => pageLink(number)" label="글 목록 페이지" />
    </template>
  </section>
</template>

<style scoped>
.write { min-height: var(--control); }
.toolbar { display: flex; flex-wrap: wrap-reverse; align-items: center; justify-content: space-between; gap: 10px 16px; }
.sorts { display: flex; max-width: 100%; overflow-x: auto; border: 1px solid var(--line); border-radius: var(--radius-btn); }
.sorts__item { flex: 1 0 auto; min-height: calc(var(--control) - 2px); padding: 0 14px; border: 0; background: var(--ground); color: var(--ink-2); font: 600 var(--fs-small)/1.2 var(--font-sans); white-space: nowrap; cursor: pointer; }
.sorts__item + .sorts__item { border-left: 1px solid var(--line); }
.sorts__item:hover { background: var(--brand-tint); }
.sorts__item[aria-pressed='true'] { background: var(--brand); color: var(--on-brand); }
.sorts__item:focus-visible { outline-offset: -3px; }
.search { display: flex; flex: 0 1 420px; gap: 8px; }
.search .input { flex: 1; min-width: 0; }
.search .btn { flex: none; min-height: var(--control); }
@media (max-width: 767px) {
  .toolbar > * { flex: 1 1 100%; }
  .sorts__item { padding: 0 10px; }
}

.board { border-top: 2px solid var(--brand); font-size: var(--fs-small); color: var(--ink-2); }
.board__head { display: none; }
.row__category { color: var(--brand); font-weight: 600; }
.row { display: flex; flex-wrap: wrap; align-items: center; gap: 2px 12px; padding: 12px 4px; border-bottom: 1px solid var(--line); }
.row:hover { background: var(--brand-tint); }
.row__main { order: -1; flex-basis: 100%; min-width: 0; }
.row__main > * + * { margin-left: 8px; }
.page .board .row__title { padding-block: 4px; color: var(--ink); font-size: var(--fs-body); font-weight: 600; text-decoration: none; }
.page .board .row__title:hover { color: var(--brand); text-decoration: underline; }
.page .board .row__title:visited { color: var(--ink-2); }
.row__comments, .row__num { display: inline-flex; align-items: center; gap: 4px; font-variant-numeric: tabular-nums; }
.row__comments { color: var(--ink-2); }
.row__main .row__tags { margin: 6px 0 0; }

/* 넓은 화면은 열을 맞춘 게시판. 아이콘은 머리글이 대신한다(화면 낭독기 이름은 남는다). */
@media (min-width: 768px) {
  .board__head, .row { display: grid; grid-template-columns: 5.5em minmax(0, 1fr) 10em 5em 4em; gap: 8px; padding: 10px 6px; }
  .board--views .board__head, .board--views .row { grid-template-columns: 5.5em minmax(0, 1fr) 10em 5em 3.5em 4em; }
  .board__head { border-bottom: 1px solid var(--line); background: #f6f7fa; font-weight: 700; text-align: center; }
  .row__main { order: 0; }
  .row__category { text-align: center; }
  .row__author { overflow: hidden; text-align: center; text-overflow: ellipsis; white-space: nowrap; }
  .row__date { text-align: center; }
  .row__num { justify-content: center; }
  .row__main .row__tags { display: inline-flex; margin: 0 0 0 8px; vertical-align: middle; }
}
</style>
