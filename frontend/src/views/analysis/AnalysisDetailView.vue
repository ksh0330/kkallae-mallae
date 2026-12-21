<script setup>
defineProps({
  analysisId: {
    type: String,
    required: true,
  },
})
</script>

<template>
  <section class="page-card">
    <h1 class="page-title">분석 결과 (#{{ analysisId }})</h1>
    <p class="page-subtitle">
      취약점 판정, 수정 버전 후보 추천, AI Evidence 설명 화면 영역입니다. (하연주 담당)
    </p>
  </section>
</template>
