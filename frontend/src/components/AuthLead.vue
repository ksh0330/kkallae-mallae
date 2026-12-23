<script setup>
import AppIcon from './AppIcon.vue'

// 로그인·회원가입 화면의 짧은 소개
const POINTS = ['우리 팀 환경에 맞는 버전인지', '알려진 취약점은 없는지']
</script>

<template>
  <div class="muted">
    <p>깔기 전에 확인하세요.</p>
    <ul>
      <li v-for="point in POINTS" :key="point"><AppIcon name="check" />{{ point }}</li>
    </ul>
  </div>
</template>

<style scoped>
ul { display: grid; gap: 4px; margin-top: 8px; }
li { display: flex; align-items: center; gap: 8px; }
.app-icon { color: var(--brand); }
</style>
