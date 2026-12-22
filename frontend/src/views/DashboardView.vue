<script setup>
import { useAuthStore } from '@/stores/auth'
import RecentProjects from './RecentProjects.vue'

const authStore = useAuthStore()
</script>

<template>
  <section class="stack">
    <h1 class="h1">대시보드</h1>
    <p class="muted">
      AI가 추천한 패키지를 설치하기 전에, 팀 환경에서 함께 설치되는지와 알려진 취약점이 남는지 확인하고
      팀의 기준으로 남깁니다.
    </p>

    <RecentProjects v-if="authStore.isAuthenticated" />
    <div v-else class="actions">
      <RouterLink class="btn btn--main" :to="{ name: 'register' }">회원가입</RouterLink>
      <RouterLink class="btn" :to="{ name: 'login' }">로그인</RouterLink>
    </div>
  </section>
</template>
