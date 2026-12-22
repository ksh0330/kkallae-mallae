<script setup>
import { reactive } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useSubmit } from '@/composables/useSubmit'
import { resolveRedirect } from '@/router/redirect'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const form = reactive({ username: '', password: '' })

const { isPending, message, fields, submit } = useSubmit(async () => {
  await authStore.login({ ...form })
  await router.replace(resolveRedirect(router, route.query.redirect))
})
</script>

<template>
  <section class="stack narrow">
    <h1 class="h1">로그인</h1>
    <p v-if="authStore.isExpired" role="status">로그인이 만료되었습니다. 다시 로그인하세요.</p>

    <form class="panel stack" @submit.prevent="submit()">
      <FormField
        v-model="form.username"
        label="사용자명"
        name="username"
        autocomplete="username"
        autocapitalize="none"
        required
        :errors="fields.username"
      />
      <FormField
        v-model="form.password"
        label="비밀번호"
        name="password"
        type="password"
        autocomplete="current-password"
        required
        :errors="fields.password"
      />
      <ErrorText v-if="message">{{ message }}</ErrorText>
      <div class="actions">
        <button class="btn btn--main" type="submit" :disabled="isPending">
          {{ isPending ? '로그인 중…' : '로그인' }}
        </button>
      </div>
    </form>

    <p class="muted">
      계정이 없나요?
      <RouterLink :to="{ name: 'register', query: route.query }">회원가입</RouterLink>
    </p>
  </section>
</template>

<style scoped>
.narrow {
  width: 100%;
  max-width: 480px;
}
</style>
