<script setup>
import { useAuthStore } from '@/stores/auth'
import RecentProjects from './RecentProjects.vue'

const authStore = useAuthStore()
</script>

<template>
  <section class="stack">
    <template v-if="authStore.isAuthenticated">
      <div class="page-head">
        <h1 class="h1">내 프로젝트</h1>
        <RouterLink class="btn btn--main" :to="{ name: 'project-list', query: { new: '1' } }">새 프로젝트</RouterLink>
      </div>
      <RecentProjects />
    </template>

    <template v-else>
      <h1 class="h1">깔기 전에 확인하세요</h1>
      <p class="muted">
        AI가 추천한 패키지를 설치하기 전에, 팀 환경에서 함께 설치되는지와 알려진 취약점이 남는지 확인하고
        팀의 기준으로 남깁니다.
      </p>
      <div class="actions">
        <RouterLink class="btn btn--main" :to="{ name: 'login' }">로그인</RouterLink>
        <RouterLink class="btn" :to="{ name: 'register' }">회원가입</RouterLink>
      </div>
    </template>
  </section>
</template>
