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
import { checkEmail, checkPassword, checkUsername, PASSWORD_HINT, PASSWORD_MAX, USERNAME_MAX } from './signupRules'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const form = reactive({ username: '', email: '', password: '', password_confirm: '' })

const { isPending, message, fields, submit } = useSubmit(async () => {
  await authStore.register({ ...form })
  await router.replace(resolveRedirect(router, route.query.redirect))
})
// 입력이 틀려 제출이 막히면 submit이 실행되지 않으므로, 누를 때 이전 오류를 먼저 지운다.
function clearErrors() {
  message.value = ''
  fields.value = {}
}
const checkConfirm = (value) => (value === form.password ? '' : '비밀번호가 일치하지 않습니다.')
</script>

<template>
  <div class="auth">
    <div class="auth__body">
      <div class="stack">
        <h1 class="h1">회원가입</h1>
        <AuthLead />
      </div>

      <form class="auth__form" @submit.prevent="submit()">
        <FormField
          v-model="form.username"
          label="사용자명"
          name="username"
          autocomplete="username"
          autocapitalize="none"
          :maxlength="USERNAME_MAX"
          :check="checkUsername"
          required
          :errors="fields.username"
        />
        <FormField
          v-model="form.email"
          label="이메일"
          name="email"
          type="email"
          maxlength="254"
          :check="checkEmail"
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
          :maxlength="PASSWORD_MAX"
          :check="checkPassword"
          :hint="PASSWORD_HINT"
          required
          :errors="fields.password"
        />
        <FormField
          v-model="form.password_confirm"
          label="비밀번호 확인"
          name="password_confirm"
          :check="checkConfirm"
          type="password"
          autocomplete="new-password"
          required
          :errors="fields.password_confirm"
        />
        <ErrorText v-if="message">{{ message }}</ErrorText>
        <button class="btn btn--main btn--cta" type="submit" :disabled="isPending" @click="clearErrors">
          <span v-if="isPending" class="spinner" aria-hidden="true" />{{ isPending ? '가입하는 중' : '가입하기' }}
        </button>
      </form>

      <p class="muted">
        이미 계정이 있나요?
        <RouterLink :to="{ name: 'login', query: route.query }">로그인</RouterLink>
      </p>
    </div>
    <AuthImage />
  </div>
</template>
