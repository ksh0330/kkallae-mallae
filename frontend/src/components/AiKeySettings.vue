<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { aiUsage, checkAiKey, refreshAiUsage, registerAiKey } from '@/api/ai'
import AiQuota from '@/components/AiQuota.vue'
import { AI_PROVIDERS, aiKey, removeAiKey, saveAiKey } from '@/api/aiKey'
import { parseApiError } from '@/api/errors'
import ChoiceField from '@/components/ChoiceField.vue'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { showToast } from '@/composables/useToast'
import { useAuthStore } from '@/stores/auth'

// 본인의 AI 키 등록, 바꾸기, 지우기. 저장한 키는 끝 4자리만 보여준다.
const authStore = useAuthStore()
const form = reactive({ provider: AI_PROVIDERS[0].value, model: AI_PROVIDERS[0].models[0].value, key: '' })
const isEditing = ref(!aiKey.value)
const isChecking = ref(false)
const result = ref(null)

const provider = computed(() => AI_PROVIDERS.find((item) => item.value === form.provider))
const saved = computed(() => {
  if (!aiKey.value) return null
  const found = AI_PROVIDERS.find((item) => item.value === aiKey.value.provider)
  return {
    provider: found?.label ?? aiKey.value.provider,
    model: found?.models.find((item) => item.value === aiKey.value.model)?.label ?? aiKey.value.model,
    tail: aiKey.value.key.slice(-4),
    isChecked: aiKey.value.checked === true,
  }
})

// 최근 7일의 기록. 서버에는 날짜, 회사, 모델, 횟수, 토큰 수만 있다.
const history = computed(() =>
  (aiUsage.value?.own_key?.days ?? []).map((row) => {
    const company = AI_PROVIDERS.find((item) => item.value === row.provider)
    const [, month, day] = row.date.split('-').map(Number)
    return {
      ...row,
      day: `${month}월 ${day}일`,
      company: company?.label ?? row.provider,
      modelName: company?.models.find((item) => item.value === row.model)?.label.replace(/ \(.*\)$/, '') ?? row.model,
      tokenText: row.tokens === null ? '알 수 없음' : row.tokens.toLocaleString('ko-KR'),
    }
  }),
)

watch(
  () => form.provider,
  () => {
    if (!provider.value.models.some((item) => item.value === form.model)) form.model = provider.value.models[0].value
    // 다른 회사의 키가 그대로 저장되지 않게 한다.
    form.key = ''
    result.value = null
  },
)
// 저장한 뒤 입력란을 비울 때는 결과를 남긴다.
watch(form, () => form.key && (result.value = null))

const checkKey = (value) => (/^[!-~]{8,400}$/.test(value.trim()) ? '' : '키를 다시 복사해 붙여 넣어 주세요.')

function edit() {
  if (aiKey.value) Object.assign(form, { provider: aiKey.value.provider, model: aiKey.value.model })
  result.value = null
  isEditing.value = true
}

// 틀린 키는 저장하지 않는다. 통신 문제로 확인하지 못했으면 저장하고 그렇다고 표시한다.
async function save() {
  if (isChecking.value) return
  isChecking.value = true
  result.value = null
  const { saved: isSaved, checked, message } = await registerAiKey({ ...form, owner: authStore.user?.id })
  isChecking.value = false
  if (!isSaved) {
    result.value = { ok: false, text: message }
    return
  }
  form.key = ''
  isEditing.value = false
  if (checked) showToast('연결을 확인하고 AI 키를 저장했습니다.')
  else result.value = { ok: false, text: `키를 저장했지만 확인하지 못했습니다. ${message}` }
  refreshAiUsage()
}

function remove() {
  removeAiKey()
  form.key = ''
  isEditing.value = true
  result.value = null
  showToast('AI 키를 지웠습니다.')
  refreshAiUsage()
}

async function test() {
  const value = aiKey.value
  isChecking.value = true
  result.value = null
  try {
    await checkAiKey(value)
    if (aiKey.value === value) saveAiKey({ ...value, checked: true })
    result.value = { ok: true, text: '연결됐습니다. 잔액과 사용 한도는 여기서 알 수 없습니다.' }
  } catch (error) {
    const { code, message } = parseApiError(error)
    if (code === 'AI_KEY_INVALID' && aiKey.value === value) saveAiKey({ ...value, checked: false })
    result.value = { ok: false, text: message }
  } finally {
    isChecking.value = false
  }
}
</script>

<template>
  <section class="section stack" aria-labelledby="ai-key-heading">
    <h2 id="ai-key-heading" class="h2">내 AI 키</h2>
    <p class="small muted">
      <span class="line">등록하면 AI 기능이 내 키를 쓰고, 하루 횟수는 줄지 않습니다. 요금은 내 계정에 청구됩니다.</span>
      <span class="line">키는 이 탭에만 두고 서버에 저장하지 않습니다. 탭을 닫거나 로그아웃하면 지워집니다.</span>
    </p>
    <AiQuota />

    <template v-if="saved && !isEditing">
      <p class="panel saved">
        <strong>{{ saved.provider }}</strong> {{ saved.model }}
        <span class="muted">키 ••••{{ saved.tail }}</span>
        <span v-if="!saved.isChecked" class="unchecked">아직 확인하지 않은 키</span>
      </p>
      <div class="actions">
        <button class="btn" type="button" :disabled="isChecking" @click="test">
          <span v-if="isChecking" class="spinner" aria-hidden="true" />{{ isChecking ? '확인하는 중' : '연결 확인' }}
        </button>
        <button class="btn btn--text" type="button" @click="edit">바꾸기</button>
        <button class="btn btn--text" type="button" @click="remove">지우기</button>
      </div>
    </template>

    <form v-else class="stack" @submit.prevent="save">
      <ChoiceField v-model="form.provider" label="회사" name="ai_provider" :options="AI_PROVIDERS" />
      <ChoiceField v-model="form.model" label="모델" name="ai_model" :options="provider.models" />
      <FormField
        v-model="form.key" label="API 키" name="ai_key" secret autocomplete="off" spellcheck="false"
        :check="checkKey" required
      />
      <div class="actions actions--end">
        <button v-if="saved" class="btn btn--text" type="button" :disabled="isChecking" @click="isEditing = false">취소</button>
        <button class="btn btn--main" type="submit" :disabled="isChecking">
          <span v-if="isChecking" class="spinner" aria-hidden="true" />{{ isChecking ? '확인하는 중' : '확인하고 저장' }}
        </button>
      </div>
    </form>

    <p v-if="result?.ok" role="status">{{ result.text }}</p>
    <ErrorText v-else-if="result">{{ result.text }}</ErrorText>

    <template v-if="history.length">
      <h3 class="history__title">최근 7일 사용 기록</h3>
      <table class="table table--cards">
        <thead>
          <tr><th scope="col">날짜</th><th scope="col">회사</th><th scope="col">모델</th><th scope="col">횟수</th><th scope="col">토큰</th></tr>
        </thead>
        <tbody>
          <tr v-for="row in history" :key="`${row.date} ${row.provider} ${row.model}`">
            <td data-label="날짜">{{ row.day }}</td>
            <td data-label="회사">{{ row.company }}</td>
            <td data-label="모델">{{ row.modelName }}</td>
            <td data-label="횟수">{{ row.requests }}회</td>
            <td data-label="토큰">{{ row.tokenText }}</td>
          </tr>
        </tbody>
      </table>
      <p class="small muted">키와 질문 내용은 저장하지 않습니다. 정확한 요금은 회사의 사용량 화면에서 확인해 주세요.</p>
    </template>
  </section>
</template>

<style scoped>
.line { display: block; }
.history__title { margin: 8px 0 0; font-size: var(--fs-lead); font-weight: 700; }
.unchecked { color: var(--review); font-weight: 700; }
.saved { display: flex; flex-wrap: wrap; gap: 4px 12px; margin: 0; overflow-wrap: anywhere; }
</style>
