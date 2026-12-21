<script setup>
import { onMounted, ref } from 'vue'
import apiClient from '@/api/client'

const apiStatus = ref('checking')
const apiDetail = ref('')

onMounted(async () => {
  try {
    const response = await apiClient.get('/health/')
    apiStatus.value = response.data?.status === 'ok' ? 'ok' : 'warn'
    apiDetail.value = response.data?.service || 'connected'
  } catch (error) {
    apiStatus.value = 'error'
    apiDetail.value = error?.message || '백엔드 연결 실패'
  }
})
</script>

<template>
  <section class="page-card">
    <h1 class="page-title">DepVerdict 대시보드</h1>
    <p class="page-subtitle">
      Python 프로젝트 의존성 분석 및 보안 취약점 대응 플랫폼 초기 뼈대입니다.
    </p>

    <div>
      <strong>Backend API 상태: </strong>
      <span v-if="apiStatus === 'checking'" class="badge badge-warn">확인 중...</span>
      <span v-else-if="apiStatus === 'ok'" class="badge badge-ok">연결됨 ({{ apiDetail }})</span>
      <span v-else class="badge badge-err">조회 실패/미확인 ({{ apiDetail }})</span>
    </div>
  </section>
</template>
