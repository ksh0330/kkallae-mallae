<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router'
import { parseApiError } from '@/api/errors'
import { listPackages } from '@/api/packages'
import AppIcon from '@/components/AppIcon.vue'
import AppSkeleton from '@/components/AppSkeleton.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import { LAST_QUERY, formatDate, latestVulnerabilities, objectParticle } from './labels'
import { plainSummary } from './plainNames'
import PackagePagination from './PackagePagination.vue'
import { saveList, savedList } from './remember'
import StatusTag from './StatusTag.vue'

const PAGE_SIZE = 20

const route = useRoute()
const router = useRouter()
const text = ref('')
// 상세에서 돌아오면 보던 목록을 먼저 그려 위치를 맞추고, 그동안 새로 불러온다.
const saved = savedList(route.fullPath)
const result = ref(saved?.data ?? null)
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
    // 상세 화면에서 돌아올 때 검색어와 쪽이 남게 한다.
    sessionStorage.setItem(LAST_QUERY, JSON.stringify(route.query))
    text.value = query.value
    load()
  },
  { immediate: true },
)

onBeforeRouteLeave(() => {
  if (!isLoading.value && !errorMessage.value) saveList(route.fullPath, result.value)
})
// 브라우저의 뒤로 가기는 라우터가 위치를 맞춘다. '패키지 목록' 링크는 새로 이동하는 것이라 직접 맞춘다.
onMounted(() => {
  if (saved && window.history.state?.restore) requestAnimationFrame(() => window.scrollTo(0, saved.top))
})
</script>

<template>
  <section class="stack">
    <h1 class="h1">패키지 검색</h1>
    <p class="muted">Python 공개 저장소(PyPI)의 패키지를 이름이나 용도로 찾습니다.</p>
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
          placeholder="예: requests, 암호화, 웹 프레임워크"
        />
      </div>
      <button class="btn btn--main" type="submit"><AppIcon name="search" />검색</button>
    </form>

    <section class="section stack" aria-label="패키지 목록">
      <AppSkeleton v-if="isLoading && !result?.count" kind="table" :rows="8" />
      <div v-else-if="errorMessage" class="state state--error stack" role="alert">
        <p>{{ errorMessage }}</p>
        <button class="btn" type="button" @click="load">다시 시도</button>
      </div>
      <div v-else-if="!result?.count" class="state stack">
        <p v-if="result?.suggestion" class="suggestion">
          혹시 <RouterLink :to="{ name: 'package-list', query: { q: result.suggestion } }">{{ result.suggestion }}</RouterLink>{{ objectParticle(result.suggestion) }} 찾으셨나요?
        </p>
        <p>
          <SentenceLines
            :text="query
              ? `'${query}'에 맞는 패키지가 수집한 목록에 없습니다. 단어를 줄이거나 영어로 찾아보세요.`
              : '아직 수집한 패키지가 없습니다.'"
          />
        </p>
      </div>
      <template v-else>
        <table class="table packages" :aria-busy="isLoading">
          <thead>
            <tr>
              <th scope="col" class="c-name">패키지</th>
              <th scope="col" class="c-version">최신 버전</th>
              <th scope="col" class="c-count">최신 버전 취약점</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in result.results" :key="item.normalized_name">
              <td>
                <RouterLink class="name" :to="{ name: 'package-detail', params: { name: item.normalized_name } }">
                  {{ item.name }}
                </RouterLink>
                <p class="summary muted">{{ plainSummary(item.normalized_name) || item.summary || '설명 없음' }}</p>
              </td>
              <td class="pkg">
                <span class="version">{{ item.latest_version }}</span>
                <span class="date small muted">{{ formatDate(item.latest_released_at) }} 배포</span>
              </td>
              <td class="pkg">
                <StatusTag :tone="latestVulnerabilities(item).tone">{{ latestVulnerabilities(item).text }}</StatusTag>
                <span v-if="item.clean_version" class="record small">미발견 버전 {{ item.clean_version }}</span>
              </td>
            </tr>
          </tbody>
        </table>
        <PackagePagination :page="page" :total-pages="pageCount" :to="pageLink" />
      </template>
    </section>
  </section>
</template>

<style scoped>
.packages .c-version {
  width: 27%;
}

.packages .c-count {
  width: 22%;
}

@media (min-width: 768px) {
  .packages .c-version {
    width: 22%;
  }

  .packages .c-count {
    width: 16%;
  }
}

.suggestion {
  color: var(--ink);
  font-size: var(--fs-lead);
}

.suggestion a {
  font-weight: 700;
  text-decoration: underline;
}

.summary {
  font-size: var(--fs-small);
}

/* 미발견 버전은 판정 아래 줄에 둔다. */
.record {
  display: block;
  margin-top: 4px;
}

.date {
  display: none;
}

@media (min-width: 768px) {
  .date {
    display: block;
  }
}

/* 발표 화면에서 검색창과 결과가 가장 먼저 보이게 한다. */
@media (min-width: 1012px) {
  .summary {
    display: -webkit-box;
    overflow: hidden;
    font-size: var(--fs-body);
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
  }

  .version {
    font-size: var(--fs-lead);
    font-weight: 600;
  }

  .packages .tag {
    font-size: var(--fs-body);
  }
}
</style>
