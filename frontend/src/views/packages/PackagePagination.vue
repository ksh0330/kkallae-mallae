<script setup>
import AppPagination from '@/components/AppPagination.vue'

defineProps({
  page: { type: Number, required: true },
  totalPages: { type: Number, required: true },
  // 쪽 번호를 받아 이동할 위치를 돌려주는 함수
  to: { type: Function, required: true },
})
</script>

<template>
  <AppPagination :page="page" :total-pages="totalPages" :to="to" label="패키지 목록 페이지" />
</template>
