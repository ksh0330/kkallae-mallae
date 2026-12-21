<script setup>
defineProps({
  projectId: {
    type: String,
    required: true,
  },
})
</script>

<template>
  <section class="page-card">
    <h1 class="page-title">프로젝트 상세 (#{{ projectId }})</h1>
    <p class="page-subtitle">
      의존성 파일 업로드, 분석 이력, 재검증 화면을 연결할 영역입니다.
    </p>
  </section>
</template>
