<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { checkAiKey } from '@/api/ai'
import { AI_PROVIDERS, aiKey, removeAiKey, saveAiKey } from '@/api/aiKey'
import { AUTH_TOKEN_STORAGE_KEY } from '@/api/client'
import { parseApiError } from '@/api/errors'
import ChoiceField from '@/components/ChoiceField.vue'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { showToast } from '@/composables/useToast'

// 본인의 AI 키 등록, 바꾸기, 지우기. 저장한 키는 끝 4자리만 보여준다.
const form = reactive({ provider: 'openai', model: AI_PROVIDERS[0].models[0].value, key: '' })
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
  }
})

watch(
  () => form.provider,
  () => {
    if (!provider.value.models.some((item) => item.value === form.model)) form.model = provider.value.models[0].value
    // 다른 회사의 키가 그대로 저장되지 않게 한다.
    form.key = ''
  },
)
watch(form, () => (result.value = null))

const checkKey = (value) => (/^[!-~]{8,400}$/.test(value) ? '' : '키를 다시 복사해 붙여 넣어 주세요.')

function edit() {
  if (aiKey.value) Object.assign(form, { provider: aiKey.value.provider, model: aiKey.value.model })
  result.value = null
  isEditing.value = true
}

function save() {
  saveAiKey({ ...form, key: form.key.trim(), owner: localStorage.getItem(AUTH_TOKEN_STORAGE_KEY) })
  form.key = ''
  isEditing.value = false
  result.value = null
  showToast('AI 키를 저장했습니다.')
}

function remove() {
  removeAiKey()
  form.key = ''
  isEditing.value = true
  result.value = null
  showToast('AI 키를 지웠습니다.')
}

async function test(value) {
  if (!checkKey(value.key)) {
    isChecking.value = true
    result.value = null
    try {
      await checkAiKey(value)
      result.value = { ok: true, text: '연결됐습니다. 잔액과 사용 한도는 여기서 알 수 없습니다.' }
    } catch (error) {
      result.value = { ok: false, text: parseApiError(error).message }
    } finally {
      isChecking.value = false
    }
  } else {
    result.value = { ok: false, text: '키를 먼저 넣어 주세요.' }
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

    <template v-if="saved && !isEditing">
      <p class="panel saved">
        <strong>{{ saved.provider }}</strong> {{ saved.model }}
        <span class="muted">키 ••••{{ saved.tail }}</span>
      </p>
      <div class="actions">
        <button class="btn" type="button" :disabled="isChecking" @click="test(aiKey)">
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
        v-model="form.key" label="API 키" name="ai_key" type="password" autocomplete="off" spellcheck="false"
        :check="checkKey" required
      />
      <div class="actions actions--end">
        <button v-if="saved" class="btn btn--text" type="button" @click="isEditing = false">취소</button>
        <button class="btn" type="button" :disabled="isChecking" @click="test({ ...form, key: form.key.trim() })">
          <span v-if="isChecking" class="spinner" aria-hidden="true" />{{ isChecking ? '확인하는 중' : '연결 확인' }}
        </button>
        <button class="btn btn--main" type="submit">저장</button>
      </div>
    </form>

    <p v-if="result?.ok" role="status">{{ result.text }}</p>
    <ErrorText v-else-if="result">{{ result.text }}</ErrorText>
  </section>
</template>

<style scoped>
.line { display: block; }
.saved { display: flex; flex-wrap: wrap; gap: 4px 12px; margin: 0; overflow-wrap: anywhere; }
</style>
