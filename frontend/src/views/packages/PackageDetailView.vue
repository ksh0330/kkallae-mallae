<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { parseApiError } from '@/api/errors'
import { getPackage } from '@/api/packages'
import AppSkeleton from '@/components/AppSkeleton.vue'
import BackLink from '@/components/BackLink.vue'
import ExternalLink from '@/components/ExternalLink.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import { useAuthStore } from '@/stores/auth'
import { SEVERITY, groupFindings } from '@/views/analysis/labels'
import AlternativeSection from './AlternativeSection.vue'
import { DEPENDENCY_NOTE, LAST_QUERY, SECURITY, formatDate } from './labels'
import { plainSummary } from './plainNames'
import RequestLink from './RequestLink.vue'
import StatusTag from './StatusTag.vue'

const FIRST = 10
const lastQuery = JSON.parse(sessionStorage.getItem(LAST_QUERY) || '{}')

const props = defineProps({
  name: { type: String, required: true },
})

const route = useRoute()
const authStore = useAuthStore()
const item = ref(null)
const isLoading = ref(true)
const isMissing = ref(false)
const errorMessage = ref('')
const showAll = ref(false)
let latest = 0

// 별칭으로 묶인 레코드 중 일부만 최신 버전에 해당할 수 있다. 그때 요약과 수정 버전은 해당하는 레코드의 것만 쓴다.
const groups = computed(() => {
  const records = item.value.vulnerabilities
  const affecting = groupFindings(records.filter((record) => record.affects_latest))
  const all = new Map(groupFindings(records).map((group) => [group.id, group]))
  const affectingIds = new Set(affecting.map((group) => group.id))
  return [
    ...affecting.map((group) => ({ ...all.get(group.id), ...pick(group), affected: true })),
    ...[...all.values()].filter((group) => !affectingIds.has(group.id)).map((group) => ({ ...group, affected: false })),
  ]
})
const pick = ({ severity, summary, fixedVersions }) => ({ severity, summary, fixedVersions })
// 최신 버전에 해당하는 것과 지난 버전의 기록을 나눈다. 확인하지 못했으면 지난 기록이라고 단정하지 않는다.
const parts = computed(() => {
  const isUnknown = item.value.security_status === 'unknown'
  const shown = showAll.value ? groups.value : groups.value.slice(0, FIRST)
  const part = (affected, title, note) => ({
    title,
    note,
    count: groups.value.filter((group) => group.affected === affected).length,
    shown: shown.filter((group) => group.affected === affected),
  })
  const latest = part(true, `최신 버전 ${item.value.latest_version}`, '')
  if (latest.count) latest.title += '에 해당'
  else latest.note = isUnknown ? '해당하는 취약점이 있는지 확인하지 못했습니다.' : '해당하는 취약점은 찾지 못했습니다.'
  const past = part(false, isUnknown ? '등록된 기록' : '과거 기록', isUnknown ? '최신 버전에 해당하는지는 확인하지 못했습니다.' : '')
  return [latest, past].filter((each) => each.count || each.note)
})

const headline = computed(() => {
  const { security_status: status, latest_version: version, latest_vulnerability_count: count } = item.value
  if (status === 'affected') return `최신 버전 ${version}에 해당하는 알려진 취약점이 ${count}개 있습니다.`
  if (status === 'unknown') return `최신 버전 ${version}에 취약점이 있는지 확인하지 못했습니다.`
  return `최신 버전 ${version}에 해당하는 알려진 취약점은 찾지 못했습니다.`
})

async function load() {
  const request = ++latest
  isLoading.value = true
  isMissing.value = false
  errorMessage.value = ''
  showAll.value = false
  item.value = null
  try {
    const { data } = await getPackage(props.name)
    if (request === latest) item.value = data
  } catch (error) {
    if (request !== latest) return
    const parsed = parseApiError(error)
    isMissing.value = parsed.status === 404
    errorMessage.value = isMissing.value
      ? '수집한 목록에 없는 패키지입니다.'
      : parsed.message
  } finally {
    if (request === latest) isLoading.value = false
  }
}

watch(() => props.name, load, { immediate: true })
</script>

<template>
  <section class="stack">
    <BackLink :to="{ name: 'package-list', query: lastQuery, state: { restore: true } }">패키지 목록</BackLink>

    <AppSkeleton v-if="isLoading" kind="article" />
    <div v-else-if="errorMessage" class="state state--error stack" role="alert">
      <p><SentenceLines :text="errorMessage" /></p>
      <button v-if="!isMissing" class="btn" type="button" @click="load">다시 시도</button>
    </div>

    <template v-else>
      <h1 class="h1">{{ item.name }}</h1>
      <p v-if="plainSummary(item.normalized_name)">{{ plainSummary(item.normalized_name) }}</p>
      <p v-if="item.summary" :class="{ 'small muted': plainSummary(item.normalized_name) }">{{ item.summary }}</p>
      <div class="status">
        <StatusTag :tone="SECURITY[item.security_status].tone">{{ SECURITY[item.security_status].text }}</StatusTag>
        <p>{{ headline }}</p>
      </div>
      <p v-if="item.clean_version"><strong>알려진 취약점 없음 버전 {{ item.clean_version }}</strong></p>
      <RequestLink v-if="authStore.isAuthenticated" :name="item.normalized_name" />
      <p v-else>
        <RouterLink :to="{ name: 'login', query: { redirect: route.fullPath } }">로그인</RouterLink>하면 팀 프로젝트에 추가
        요청을 올릴 수 있습니다.
      </p>

      <div class="split">
        <section class="section stack">
          <h2 class="h2">최근 버전</h2>
          <table v-if="item.versions.length" class="table versions">
            <thead>
              <tr>
                <th scope="col">버전</th>
                <th scope="col">배포일</th>
                <th scope="col">취약점</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="release in item.versions" :key="release.version">
                <td class="pkg">
                  <span class="name">{{ release.version }}</span>
                  <p v-if="release.is_prerelease" class="small muted">정식 출시 전 버전</p>
                  <p v-if="release.yanked_status === 'all'" class="small muted">제작자가 배포를 취소함</p>
                </td>
                <td class="pkg">{{ formatDate(release.released_at) }}</td>
                <td class="pkg">
                  {{ release.security_status === 'affected' ? `${release.vulnerability_count}개`
                    : release.security_status === 'unknown' ? '미확인' : '없음' }}
                </td>
              </tr>
            </tbody>
          </table>
          <p v-else class="state">수집한 버전 정보가 없습니다.</p>
        </section>

        <section class="section stack" aria-labelledby="vulnerabilities-title">
          <h2 id="vulnerabilities-title" class="h2">취약점 {{ groups.length || '' }}</h2>
          <p v-if="!groups.length" class="state">
            <SentenceLines
              :text="item.osv_status === 'no_known_vulnerabilities'
                ? '알려진 취약점을 찾지 못했습니다.'
                : '취약점 정보를 조회하지 못했습니다.'"
            />
          </p>
          <template v-else>
            <section v-for="part in parts" :key="part.title" class="stack part" :aria-label="part.title">
              <h3 class="part__title">{{ part.title }} <span v-if="part.count">{{ part.count }}개</span></h3>
              <p v-if="part.note" class="muted">{{ part.note }}</p>
              <ul v-if="part.shown.length">
                <li v-for="group in part.shown" :key="group.id" class="reason">
                  <p class="line">
                    <StatusTag v-if="SEVERITY[group.severity]" :tone="SEVERITY[group.severity].tone">
                      {{ SEVERITY[group.severity].text }}
                    </StatusTag>
                    <StatusTag v-else tone="unknown">심각도 정보 없음</StatusTag>
                  </p>
                  <p>{{ group.summary || '요약이 제공되지 않은 취약점입니다.' }}</p>
                  <p class="small muted">
                    {{ group.fixedVersions.length
                      ? `이 취약점이 수정된 버전: ${group.fixedVersions.join(', ')}`
                      : '수정된 버전이 아직 없습니다' }}
                  </p>
                  <p class="line small muted">
                    <span v-if="group.cves.length">{{ group.cves.join(', ') }}</span>
                    <ExternalLink
                      v-for="record in group.records"
                      :key="record.osv_id"
                      :href="`https://osv.dev/vulnerability/${encodeURIComponent(record.osv_id)}`"
                    >{{ record.osv_id }}</ExternalLink>
                  </p>
                </li>
              </ul>
            </section>
          </template>
          <div v-if="groups.length > FIRST && !showAll">
            <button class="btn btn--text" type="button" @click="showAll = true">취약점 {{ groups.length }}개 모두 보기</button>
          </div>
        </section>

        <AlternativeSection :name="item.normalized_name" />

        <aside class="section side stack">
          <h2 class="h2">패키지 정보</h2>
          <dl class="facts">
            <dt>Python</dt>
            <dd>{{ item.requires_python || '조건 없음' }}</dd>
            <dt>라이선스</dt>
            <dd>{{ item.license || '직접 확인 필요' }}</dd>
            <dt>다운로드</dt>
            <dd>{{ item.download_rank ? `${item.download_rank.toLocaleString()}위` : '순위 없음' }}</dd>
            <dt>수집일</dt>
            <dd>{{ formatDate(item.collected_at) }}</dd>
          </dl>
          <ul v-if="Object.keys(item.project_urls).length" class="line">
            <li v-for="(url, label) in item.project_urls" :key="label">
              <ExternalLink :href="url">{{ label }}</ExternalLink>
            </li>
          </ul>
          <h2 class="h2">함께 설치되는 패키지</h2>
          <ul v-if="item.dependencies.length">
            <li v-for="dependency in item.dependencies" :key="dependency.requirement">
              <RouterLink
                v-if="dependency.name"
                :to="{ name: 'package-detail', params: { name: dependency.name } }"
              >{{ dependency.name }}</RouterLink>
              {{ dependency.name ? dependency.specifier : dependency.requirement }}
              <span v-if="dependency.marker" class="small muted">(조건: {{ dependency.marker }})</span>
              <p v-if="plainSummary(dependency.name)" class="small muted">{{ plainSummary(dependency.name) }}</p>
            </li>
          </ul>
          <p v-else class="muted">{{ DEPENDENCY_NOTE[item.dependency_status] }}</p>
        </aside>
      </div>
    </template>
  </section>
</template>

<style scoped>
.section a {
  text-decoration: underline;
}

.status,
.line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 12px;
}

.part + .part {
  margin-top: 16px;
}

.part__title {
  margin: 0;
  font-size: var(--fs-lead);
  font-weight: 700;
}

.versions th:nth-child(1) {
  width: 36%;
}
</style>
