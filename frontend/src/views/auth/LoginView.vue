<script setup>
import { reactive } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AuthImage from '@/components/AuthImage.vue'
import AuthLead from '@/components/AuthLead.vue'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useSubmit } from '@/composables/useSubmit'
import { resolveRedirect } from '@/router/redirect'
import { useAuthStore } from '@/stores/auth'
import { checkEmail } from './signupRules'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const form = reactive({ email: '', password: '' })

const { isPending, message, fields, submit } = useSubmit(async () => {
  await authStore.login({ ...form })
  await router.replace(resolveRedirect(router, route.query.redirect))
})
// 입력이 틀려 제출이 막히면 submit이 실행되지 않으므로, 누를 때 이전 오류를 먼저 지운다.
function clearErrors() {
  message.value = ''
  fields.value = {}
}
</script>

<template>
  <div class="auth">
    <div class="auth__body">
      <div class="stack">
        <h1 class="h1">로그인</h1>
        <AuthLead />
        <p v-if="authStore.isExpired" class="lines" role="status">
          <span>로그인이 풀렸습니다. </span>
          <span>다시 로그인하세요. </span>
        </p>
      </div>

      <form class="auth__form" @submit.prevent="submit()">
        <FormField
          v-model="form.email"
          label="이메일"
          name="email"
          type="email"
          maxlength="254"
          :check="checkEmail"
          autocomplete="username"
          required
          :errors="fields.email"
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
        <button class="btn btn--main btn--cta" type="submit" :disabled="isPending" @click="clearErrors">
          <span v-if="isPending" class="spinner" aria-hidden="true" />{{ isPending ? '로그인하는 중' : '로그인' }}
        </button>
      </form>

      <p class="muted">
        계정이 없나요?
        <RouterLink :to="{ name: 'register', query: route.query }">회원가입</RouterLink>
      </p>
    </div>
    <AuthImage />
  </div>
</template>
