<script setup>
import { useAuthStore } from '@/stores/auth'
import HomeGuide from './HomeGuide.vue'
import RecentProjects from './RecentProjects.vue'
import { ENVIRONMENT_LABELS, findVerdict } from './projects/requests/verdicts'

const authStore = useAuthStore()
const sampleVerdict = findVerdict('review')
const passIcon = findVerdict('pass').icon
</script>

<template>
  <div class="stack">
    <template v-if="authStore.isAuthenticated">
      <div class="home__head">
        <h1 class="h1">내 프로젝트</h1>
        <RouterLink class="btn btn--main" :to="{ name: 'project-list', query: { new: 1 } }">새 프로젝트</RouterLink>
      </div>
      <RecentProjects />
    </template>

    <div v-else class="home">
      <div class="stack home__intro">
        <h1 class="home__title">AI가 추천한 패키지,<br />깔기 전에 확인하세요</h1>
        <p class="home__lead muted">
          우리 팀 환경에서 함께 설치되는 버전인지, 알려진 취약점이 남는지 판정하고 팀의 기준으로 남깁니다.
        </p>
        <div class="home__go">
          <RouterLink class="btn btn--main" :to="{ name: 'login' }">로그인</RouterLink>
          <RouterLink class="btn" :to="{ name: 'register' }">회원가입</RouterLink>
        </div>
      </div>

      <!-- 고정된 예시. API를 부르지 않는다. -->
      <div class="sample" role="group" aria-label="판정 예시">
        <div class="sample__in">
          <div>
            <p class="small muted">판정 예시</p>
            <p class="sample__name">python-jose</p>
          </div>
        </div>
        <div class="verdict v-review">
          <p class="verdict__word">{{ sampleVerdict.label }}</p>
          <p class="verdict__why">같이 설치되는 ecdsa에 고쳐진 버전이 없는 취약점이 남습니다.</p>
        </div>
        <ul class="sample__in">
          <li v-for="platform in ['Windows', 'macOS']" :key="platform" class="sample__env">
            <span>{{ platform }}</span>
            <span class="tag v-pass">
              <svg viewBox="0 0 16 16" fill="currentColor" fill-rule="evenodd" aria-hidden="true">
                <path :d="passIcon" />
              </svg>
              {{ ENVIRONMENT_LABELS.resolved }}
            </span>
          </li>
        </ul>
      </div>
    </div>

    <HomeGuide />
  </div>
</template>
