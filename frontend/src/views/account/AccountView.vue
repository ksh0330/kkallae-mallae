<script setup>
import { reactive, watch } from 'vue'
import { changePassword, updateMe } from '@/api/accounts'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useSubmit } from '@/composables/useSubmit'
import { showToast } from '@/composables/useToast'
import { useAuthStore } from '@/stores/auth'
import { checkEmail, checkPassword, checkUsername, PASSWORD_MAX, USERNAME_MAX } from '@/views/auth/signupRules'

const authStore = useAuthStore()
const profile = reactive({ username: '', email: '' })
const password = reactive({ current_password: '', password: '', password_confirm: '' })

watch(
  () => authStore.user,
  (user) => Object.assign(profile, { username: user?.username ?? '', email: user?.email ?? '' }),
  { immediate: true },
)

const info = useSubmit(async () => {
  const { data } = await updateMe({ ...profile })
  authStore.setUser(data)
  showToast('내 정보를 저장했습니다.')
})

const secret = useSubmit(async () => {
  const { data } = await changePassword({ ...password })
  // 서버가 새 토큰을 주면 바꿔 둔다.
  if (data?.token) authStore.setAuth(data.token, authStore.user)
  Object.assign(password, { current_password: '', password: '', password_confirm: '' })
  showToast('비밀번호를 바꿨습니다.')
})
const checkConfirm = (value) => (value === password.password ? '' : '비밀번호가 일치하지 않습니다.')
</script>

<template>
  <section class="stack account-page">
    <h1 class="h1">내 정보</h1>

    <form class="section stack" @submit.prevent="info.submit()">
      <h2 class="h2">기본 정보</h2>
      <FormField v-model="profile.username" label="사용자명" name="username" autocomplete="username" autocapitalize="none" :maxlength="USERNAME_MAX" :check="checkUsername" required :errors="info.fields.value.username" />
      <FormField v-model="profile.email" label="이메일" name="email" type="email" maxlength="254" autocomplete="email" :check="checkEmail" required :errors="info.fields.value.email" />
      <ErrorText v-if="info.message.value">{{ info.message.value }}</ErrorText>
      <div class="actions actions--end">
        <button class="btn btn--main" type="submit" :disabled="info.isPending.value">저장</button>
      </div>
    </form>

    <form class="section stack" @submit.prevent="secret.submit()">
      <h2 class="h2">비밀번호 변경</h2>
      <FormField v-model="password.current_password" label="현재 비밀번호" name="current_password" type="password" autocomplete="current-password" required :errors="secret.fields.value.current_password" />
      <FormField v-model="password.password" label="새 비밀번호" name="password" type="password" autocomplete="new-password" :maxlength="PASSWORD_MAX" :check="checkPassword" required :errors="secret.fields.value.password" />
      <FormField v-model="password.password_confirm" label="새 비밀번호 확인" name="password_confirm" type="password" autocomplete="new-password" :check="checkConfirm" required :errors="secret.fields.value.password_confirm" />
      <ErrorText v-if="secret.message.value">{{ secret.message.value }}</ErrorText>
      <div class="actions actions--end">
        <button class="btn btn--main" type="submit" :disabled="secret.isPending.value">비밀번호 변경</button>
      </div>
    </form>

    <div class="actions">
      <RouterLink class="btn" :to="{ name: 'community-list', query: { author: 'me' } }">내가 쓴 글</RouterLink>
      <RouterLink class="btn" :to="{ name: 'project-list' }">내 프로젝트</RouterLink>
    </div>
  </section>
</template>

<style scoped>
.account-page { width: 100%; max-width: 640px; margin-inline: auto; }
</style>
