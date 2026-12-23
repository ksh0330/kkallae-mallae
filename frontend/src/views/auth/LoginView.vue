<script setup>
import { reactive } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AuthImage from '@/components/AuthImage.vue'
import AuthLead from '@/components/AuthLead.vue'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useFocusInvalid } from '@/composables/useFocusInvalid'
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
const { formRef, send } = useFocusInvalid(submit)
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

      <form ref="formRef" class="auth__form" @submit.prevent="send">
        <FormField
          v-model="form.username"
          label="사용자명"
          name="username"
          autocomplete="username"
          autocapitalize="none"
          maxlength="150"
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
        <button class="btn btn--main" type="submit" :disabled="isPending">
          {{ isPending ? '로그인 중…' : '로그인' }}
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
