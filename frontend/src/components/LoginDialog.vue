<script setup>
import { ref } from 'vue'
import { useRoute } from 'vue-router'
import AppDialog from './AppDialog.vue'

// 로그인해야 쓸 수 있는 기능을 눌렀을 때 보여준다. 로그인하면 to로, 없으면 보던 화면으로 돌아온다.
const props = defineProps({
  // 예: 좋아요를 누르려면 로그인하세요.
  text: { type: String, required: true },
  to: { type: String, default: '' },
})

const route = useRoute()
const dialog = ref(null)
const link = (name) => ({ name, query: { redirect: props.to || route.fullPath } })
defineExpose({ open: () => dialog.value.open() })
</script>

<template>
  <AppDialog ref="dialog" title="로그인이 필요합니다" kind="info">
    <p>{{ text }}</p>
    <div class="actions actions--end">
      <RouterLink class="btn" :to="link('register')">회원가입</RouterLink>
      <RouterLink class="btn btn--main" :to="link('login')">로그인</RouterLink>
    </div>
  </AppDialog>
</template>
