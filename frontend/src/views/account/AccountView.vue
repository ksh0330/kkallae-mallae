<script setup>
import { reactive, watch } from 'vue'
import { changePassword, updateMe } from '@/api/accounts'
import AiKeySettings from '@/components/AiKeySettings.vue'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useSubmit } from '@/composables/useSubmit'
import { showToast } from '@/composables/useToast'
import { useAuthStore } from '@/stores/auth'
import { checkEmail, checkPassword, checkUsername, PASSWORD_MAX, USERNAME_MAX } from '@/views/auth/signupRules'

const authStore = useAuthStore()
const profile = reactive({ username: '', email: '' })
const password = reactive({ current_password: '', new_password: '', new_password_confirm: '' })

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
  // 예전 토큰은 끊기므로 새 토큰을 바로 저장한다.
  authStore.setAuth(data.token, data.user)
  Object.assign(password, { current_password: '', new_password: '', new_password_confirm: '' })
  showToast('비밀번호를 변경했습니다.')
})
const checkConfirm = (value) => (value === password.new_password ? '' : '비밀번호가 일치하지 않습니다.')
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
      <FormField v-model="password.new_password" label="새 비밀번호" name="new_password" type="password" autocomplete="new-password" :maxlength="PASSWORD_MAX" :check="checkPassword" required :errors="secret.fields.value.new_password" />
      <FormField v-model="password.new_password_confirm" label="새 비밀번호 확인" name="new_password_confirm" type="password" autocomplete="new-password" :check="checkConfirm" required :errors="secret.fields.value.new_password_confirm" />
      <ErrorText v-if="secret.message.value">{{ secret.message.value }}</ErrorText>
      <div class="actions actions--end">
        <button class="btn btn--main" type="submit" :disabled="secret.isPending.value">비밀번호 변경</button>
      </div>
    </form>

    <AiKeySettings />

    <div class="actions">
      <RouterLink class="btn btn--text" :to="{ name: 'project-list' }">내 프로젝트</RouterLink>
    </div>
  </section>
</template>

<style scoped>
.account-page { width: 100%; max-width: 640px; margin-inline: auto; }
</style>
