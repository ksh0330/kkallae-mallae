<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { createPost, getPost, updatePost } from '@/api/community'
import { parseApiError } from '@/api/errors'
import AppDialog from '@/components/AppDialog.vue'
import AppSkeleton from '@/components/AppSkeleton.vue'
import ChoiceField from '@/components/ChoiceField.vue'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useLeaveConfirm } from '@/composables/useLeaveConfirm'
import { useSubmit } from '@/composables/useSubmit'
import { showToast } from '@/composables/useToast'
import { useAuthStore } from '@/stores/auth'
import { PLATFORMS } from '@/views/projects/platforms'
import { OUTCOMES } from './outcomes'
import { checkPackage, checkPackageVersion, checkPythonVersion, checkVulnerability } from './postRules'
import { useLimitNotice } from './useLimitNotice'
import VulnerabilityPicker from './VulnerabilityPicker.vue'

const props = defineProps({
  // 없으면 새 글
  postId: { type: String, default: '' },
})

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const isNew = computed(() => !props.postId)
const isLoading = ref(false)
const errorMessage = ref('')
const EMPTY = {
  title: '',
  body: '',
  outcome: '',
  package: '',
  package_version: '',
  vulnerability: '',
  platforms: [],
  python_version: '',
}
const form = reactive({ ...EMPTY })
useLimitNotice('제목', () => form.title, 200)
useLimitNotice('내용', () => form.body, 10000)
let latestLoad = 0

// 마지막으로 불러오거나 저장한 내용과 다르면 나가기 전에 묻는다.
const saved = ref('')
const markSaved = () => (saved.value = JSON.stringify(form))
const leaveDialog = ref(null)
const { leave, stay } = useLeaveConfirm(leaveDialog, () => JSON.stringify(form) !== saved.value)

// 새 글과 수정 화면을 오가면 이 컴포넌트가 재사용되므로 대상이 바뀔 때마다 처음부터 채운다.
async function load() {
  const current = ++latestLoad
  errorMessage.value = ''
  Object.assign(form, EMPTY)
  markSaved()
  if (isNew.value) {
    isLoading.value = false
    form.package = typeof route.query.package === 'string' ? route.query.package : ''
    // 말머리 탭에서 글쓰기를 누르면 그 말머리로 시작한다.
    form.outcome = OUTCOMES.some(({ value }) => value === route.query.outcome) ? route.query.outcome : ''
    markSaved()
    return
  }
  isLoading.value = true
  try {
    const { data } = await getPost(props.postId)
    if (current !== latestLoad) return
    if (authStore.user && data.author.id !== authStore.user.id) {
      errorMessage.value = '내가 쓴 글만 수정할 수 있습니다.'
      return
    }
    for (const name of Object.keys(EMPTY)) form[name] = data[name] ?? ''
    form.package = data.package?.name ?? ''
    markSaved()
  } catch (error) {
    if (current !== latestLoad) return
    const parsed = parseApiError(error)
    errorMessage.value = parsed.status === 404 ? '없거나 삭제된 글입니다.' : parsed.message
  } finally {
    if (current === latestLoad) isLoading.value = false
  }
}

const { isPending, message, fields, submit } = useSubmit(async () => {
  const from = route.fullPath
  const { data } = await (isNew.value ? createPost({ ...form }) : updatePost(props.postId, { ...form }))
  markSaved()
  showToast(isNew.value ? '글을 등록했습니다.' : '저장했습니다.')
  // 응답 전에 다른 화면으로 이동했으면 그대로 둔다.
  if (router.currentRoute.value.fullPath === from) {
    await router.replace({ name: 'community-post', params: { postId: data.id } })
  }
})

watch(() => props.postId, load, { immediate: true })
</script>

<template>
  <section class="stack">
    <h1 class="h1">{{ isNew ? '글쓰기' : '글 수정' }}</h1>

    <AppSkeleton v-if="isLoading" kind="article" />
    <div v-else-if="errorMessage" class="state state--error stack" role="alert">
      <p>{{ errorMessage }}</p>
      <RouterLink class="btn btn--text" :to="{ name: 'community-list' }">커뮤니티 목록</RouterLink>
    </div>
    <form v-else class="split" @submit.prevent="submit()">
      <div class="stack">
        <FormField v-model="form.title" label="제목" name="title" maxlength="200" required :errors="fields.title" />
        <FormField
          v-model="form.body"
          label="내용"
          name="body"
          hint="비밀번호, 토큰, 회사 내부 주소는 적지 마세요."
          rows="14"
          maxlength="10000"
          placeholder="코드나 오류 메시지는 ``` 줄 사이에 적으면 코드 블록으로 보입니다."
          multiline
          required
          :errors="fields.body"
        />
      </div>
      <div class="side stack">
        <h2 class="h2">말머리와 환경 (선택)</h2>
        <ChoiceField v-model="form.outcome" label="말머리" name="outcome" :options="[{ value: '', label: '일반' }, ...OUTCOMES]" :errors="fields.outcome" />
        <FormField
          v-model="form.package"
          label="패키지"
          name="package"
          :check="checkPackage"
          placeholder="requests"
          maxlength="200"
          autocapitalize="none"
          spellcheck="false"
          :errors="fields.package"
        />
        <FormField
          v-model="form.package_version"
          label="패키지 버전"
          name="package_version"
          :check="checkPackageVersion"
          placeholder="2.32.0"
          maxlength="100"
          autocapitalize="none"
          :errors="fields.package_version"
        />
        <VulnerabilityPicker :package-name="form.package" @pick="form.vulnerability = $event" />
        <FormField
          v-model="form.vulnerability"
          label="취약점 ID"
          name="vulnerability"
          placeholder="CVE-2024-47081"
          hint="몰라도 됩니다. 비워 두고 내용에 겪은 문제를 적어 주세요."
          :check="checkVulnerability"
          maxlength="64"
          autocapitalize="none"
          spellcheck="false"
          :errors="fields.vulnerability"
        />
        <ChoiceField v-model="form.platforms" multiple label="운영체제" name="platforms" :options="PLATFORMS" :errors="fields.platforms" />
        <FormField
          v-model="form.python_version"
          label="Python 버전"
          name="python_version"
          :check="checkPythonVersion"
          placeholder="3.11.9"
          maxlength="20"
          :errors="fields.python_version"
        />
      </div>
      <div class="stack end">
        <ErrorText v-if="message">{{ message }}</ErrorText>
        <div class="actions actions--end">
          <RouterLink
            class="btn btn--text"
            :to="isNew ? { name: 'community-list' } : { name: 'community-post', params: { postId } }"
          >
            취소
          </RouterLink>
          <button class="btn btn--main" type="submit" :disabled="isPending">
            <span v-if="isPending" class="spinner" aria-hidden="true" />{{ isPending ? '저장하는 중' : isNew ? '글 올리기' : '저장' }}
          </button>
        </div>
      </div>
    </form>

    <AppDialog ref="leaveDialog" kind="warning" title="쓰던 글이 있어요" @close="stay">
      <p>나가면 저장하지 않은 내용이 사라집니다.</p>
      <div class="actions">
        <button class="btn" type="button" @click="leave">나가기</button>
        <button class="btn btn--main" type="button" autofocus @click="leaveDialog.close()">계속 쓰기</button>
      </div>
    </AppDialog>
  </section>
</template>

<style scoped>
/* 두 칸씩 맞춘다. */
.side :deep(.choices) { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); }
.end {
  margin-top: 16px;
}
</style>
