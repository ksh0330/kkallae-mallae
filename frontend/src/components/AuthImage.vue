<script setup>
import { ref } from 'vue'

// public 폴더의 파일이라 import로 바뀌지 않게 문자열로 넘긴다.
const small = '/images/login-720.webp'
const large = '/images/login-1120.webp'
// vite.config.js에서 파일이 있는지 확인한 값
const isFailed = ref(!__HAS_LOGIN_IMAGE__)
</script>

<!-- 로그인·회원가입 화면의 장식 이미지. 뜻이 없는 그림이라 alt를 비우고, 불러오지 못하면 그리지 않는다. -->
<template>
  <img
    v-if="!isFailed"
    class="auth__img"
    :src="large"
    :srcset="`${small} 720w, ${large} 1120w`"
    sizes="(min-width: 1012px) 560px, 100vw"
    width="1120"
    height="1400"
    alt=""
    @error="isFailed = true"
  />
</template>
