<script setup>
import AiKeySettings from '@/components/AiKeySettings.vue'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
</script>

<template>
  <section class="stack account-page">
    <h1 class="h1">내 정보</h1>
    <dl v-if="authStore.user" class="facts panel">
      <dt>사용자명</dt>
      <dd>{{ authStore.user.username }}</dd>
      <dt>이메일</dt>
      <dd>{{ authStore.user.email || '등록한 이메일이 없습니다' }}</dd>
    </dl>
    <AiKeySettings />
    <div class="actions">
      <RouterLink class="btn" :to="{ name: 'project-list' }">내 프로젝트</RouterLink>
      <RouterLink class="btn" :to="{ name: 'ai-usage' }">AI 사용 한도</RouterLink>
    </div>
  </section>
</template>

<style scoped>
.account-page { width: 100%; max-width: 640px; margin-inline: auto; }
</style>
