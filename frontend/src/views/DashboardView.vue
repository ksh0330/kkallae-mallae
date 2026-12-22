<script setup>
import { useAuthStore } from '@/stores/auth'
import GuestHome from './home/GuestHome.vue'
import RecentProjects from './RecentProjects.vue'

const authStore = useAuthStore()
</script>

<template>
  <GuestHome v-if="!authStore.isAuthenticated" />
  <section v-else class="stack">
    <div class="page-head">
      <h1 class="h1">내 프로젝트</h1>
      <RouterLink class="btn btn--main" :to="{ name: 'project-list', query: { new: '1' } }">새 프로젝트</RouterLink>
    </div>
    <RecentProjects />
  </section>
</template>
