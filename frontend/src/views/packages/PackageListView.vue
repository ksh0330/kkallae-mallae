<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { parseApiError } from '@/api/errors'
import { listPackages } from '@/api/packages'
import { formatDate, historyText } from './labels'

const PAGE_SIZE = 20

const route = useRoute()
const router = useRouter()
const text = ref('')
const result = ref(null)
const isLoading = ref(true)
const errorMessage = ref('')
let latest = 0

const query = computed(() => String(route.query.q || ''))
const page = computed(() => Math.max(1, Number.parseInt(route.query.page, 10) || 1))
const pageCount = computed(() => Math.max(1, Math.ceil((result.value?.count || 0) / PAGE_SIZE)))
const pageLink = (number) => ({
  name: 'package-list',
  query: { ...(query.value && { q: query.value }), ...(number > 1 && { page: number }) },
})

async function load() {
  const request = ++latest
  isLoading.value = true
  errorMessage.value = ''
  try {
    const { data } = await listPackages({ q: query.value || undefined, page: page.value })
    if (request === latest) result.value = data
  } catch (error) {
    if (request !== latest) return
    const parsed = parseApiError(error)
    // 없는 쪽수로 들어오면 첫 쪽을 보여준다.
    if (parsed.status === 404 && page.value > 1) router.replace(pageLink(1))
    else errorMessage.value = parsed.message
  } finally {
    if (request === latest) isLoading.value = false
  }
}

function search() {
  const q = text.value.trim()
  router.push({ name: 'package-list', query: q ? { q } : {} })
}

watch(
  [query, page],
  () => {
    if (route.name !== 'package-list') return
    text.value = query.value
    load()
  },
  { immediate: true },
)
</script>

<template>
  <section class="stack">
    <h1 class="h1">패키지</h1>
    <p class="muted">PyPI에서 많이 쓰는 패키지의 최신 버전과 알려진 취약점을 찾아봅니다.</p>

    <form class="form-row search" role="search" @submit.prevent="search">
      <div class="field">
        <label for="package-search">이름이나 용도</label>
        <input
          id="package-search"
          v-model="text"
          class="input"
          type="search"
          maxlength="100"
          autocomplete="off"
          placeholder="예: requests, jwt, yaml"
        />
      </div>
      <button class="btn btn--main" type="submit">검색</button>
    </form>

    <section class="section stack" aria-label="패키지 목록">
      <p v-if="isLoading" class="state" role="status">패키지를 불러오는 중…</p>
      <div v-else-if="errorMessage" class="state state--error stack" role="alert">
        <p>{{ errorMessage }}</p>
        <button class="btn" type="button" @click="load">다시 시도</button>
      </div>
      <p v-else-if="!result?.count" class="state">
        {{ query
          ? `'${query}'에 맞는 패키지가 수집한 목록에 없습니다. PyPI에 없다는 뜻은 아닙니다. 다른 이름이나 영어 단어로 찾아보세요.`
          : '수집한 패키지가 아직 없습니다.' }}
      </p>
      <template v-else>
        <p class="small muted" role="status">
          {{ query ? `검색 결과 ${result.count}개` : `전체 ${result.count}개, 다운로드가 많은 순서` }}
        </p>
        <table class="table packages">
          <thead>
            <tr>
              <th scope="col" class="c-name">패키지</th>
              <th scope="col" class="c-version">최신 버전</th>
              <th scope="col" class="c-date wide-only">배포일</th>
              <th scope="col" class="c-count">취약점 이력</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in result.results" :key="item.normalized_name">
              <td>
                <RouterLink class="name" :to="{ name: 'package-detail', params: { name: item.normalized_name } }">
                  {{ item.name }}
                </RouterLink>
                <p class="small muted">{{ item.summary || '설명 없음' }}</p>
              </td>
              <td class="pkg">{{ item.latest_version }}</td>
              <td class="pkg wide-only">{{ formatDate(item.latest_released_at) }}</td>
              <td class="pkg">{{ historyText(item) }}</td>
            </tr>
          </tbody>
        </table>
        <p class="small muted">
          취약점 이력은 지난 버전까지 모두 합친 수입니다. 최신 버전에 해당하는지는 패키지 화면에서 확인하세요.
        </p>
        <nav v-if="pageCount > 1" class="pages" aria-label="쪽 이동">
          <RouterLink v-if="page > 1" class="btn" :to="pageLink(page - 1)">이전</RouterLink>
          <span class="pkg">{{ page }} / {{ pageCount }}</span>
          <RouterLink v-if="page < pageCount" class="btn" :to="pageLink(page + 1)">다음</RouterLink>
        </nav>
      </template>
    </section>
  </section>
</template>

<style scoped>
.search {
  max-width: 640px;
}

.packages .c-version {
  width: 27%;
}

.packages .c-count {
  width: 22%;
}

.pages {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
}

@media (min-width: 768px) {
  .packages .c-version,
  .packages .c-date,
  .packages .c-count {
    width: 15%;
  }
}
</style>
