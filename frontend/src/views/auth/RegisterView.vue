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
const form = reactive({ username: '', email: '', password: '', password_confirm: '' })

const { isPending, message, fields, submit } = useSubmit(async () => {
  await authStore.register({ ...form })
  await router.replace(resolveRedirect(router, route.query.redirect))
})
</script>

<template>
  <section class="stack narrow">
    <h1 class="h1">회원가입</h1>

    <form class="panel stack" @submit.prevent="submit()">
      <FormField
        v-model="form.username"
        label="사용자명"
        name="username"
        autocomplete="username"
        autocapitalize="none"
        maxlength="150"
        hint="로그인할 때 쓰고, 팀원에게도 보입니다."
        required
        :errors="fields.username"
      />
      <FormField
        v-model="form.email"
        label="이메일"
        name="email"
        type="email"
        autocomplete="email"
        required
        :errors="fields.email"
      />
      <FormField
        v-model="form.password"
        label="비밀번호"
        name="password"
        type="password"
        autocomplete="new-password"
        hint="8자 이상. 숫자만 쓰거나 흔한 비밀번호는 쓸 수 없습니다."
        required
        :errors="fields.password"
      />
      <FormField
        v-model="form.password_confirm"
        label="비밀번호 확인"
        name="password_confirm"
        type="password"
        autocomplete="new-password"
        required
        :errors="fields.password_confirm"
      />
      <ErrorText v-if="message">{{ message }}</ErrorText>
      <div class="actions">
        <button class="btn btn--main" type="submit" :disabled="isPending">
          {{ isPending ? '가입 중…' : '가입하기' }}
        </button>
      </div>
    </form>

    <p class="muted">
      이미 계정이 있나요?
      <RouterLink :to="{ name: 'login', query: route.query }">로그인</RouterLink>
    </p>
  </section>
</template>

<style scoped>
.narrow {
  width: 100%;
  max-width: 480px;
}
</style>
