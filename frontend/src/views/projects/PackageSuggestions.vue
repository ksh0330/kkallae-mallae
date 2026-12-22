<script setup>
import { computed, onMounted, ref } from 'vue'
import { isExplanationEnabled, suggestPackages } from '@/api/ai'
import { getStarters } from '@/api/projects'
import AiQuota from '@/components/AiQuota.vue'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useSubmit } from '@/composables/useSubmit'

// 패키지 이름을 모를 때 용도나 만들 기능으로 고른다. 다른 폼 안에서 쓰므로 form을 만들지 않는다.
const props = defineProps({
  projectId: { type: String, default: '' },
  // 이미 고른 패키지의 정규화 이름
  picked: { type: Array, default: () => [] },
})
const emit = defineEmits(['pick'])

const purposes = ref([])
const purposeId = ref('')
const isEnabled = ref(false)
const text = ref('')
const ideas = ref(null)
const packages = computed(() =>
  purposeId.value ? purposes.value.find(({ id }) => id === purposeId.value).packages : (ideas.value ?? []),
)

const { isPending, message, fields, submit: ask } = useSubmit(async () => {
  if (text.value.trim().length < 2) return
  purposeId.value = ''
  ideas.value = null
  const { data } = await suggestPackages(text.value, props.projectId ? Number(props.projectId) : undefined)
  ideas.value = data.packages
})

function onEnter(event) {
  if (event.isComposing) return
  event.preventDefault()
  ask()
}

onMounted(async () => {
  isExplanationEnabled().then((value) => (isEnabled.value = value))
  try {
    purposes.value = (await getStarters()).purposes
  } catch {
    // 목록을 받지 못해도 직접 입력할 수 있다.
  }
})
</script>

<template>
  <div class="stack">
    <div v-if="purposes.length" class="chips" role="group" aria-label="용도로 찾기">
      <button
        v-for="purpose in purposes"
        :key="purpose.id"
        class="chip"
        type="button"
        :aria-pressed="purpose.id === purposeId"
        @click="purposeId = purpose.id === purposeId ? '' : purpose.id"
      >
        {{ purpose.label }}
      </button>
    </div>
    <div v-if="isEnabled" class="ask">
      <FormField
        v-model="text"
        label="추가할 기능을 적고 AI에게 추천받기"
        name="feature"
        placeholder="예: 구글 로그인, 올린 사진 크기 줄이기"
        maxlength="500"
        autocomplete="off"
        :errors="fields.text"
        @keydown.enter="onEnter"
      />
      <button class="btn" type="button" :disabled="isPending || text.trim().length < 2" @click="ask()">
        <AppIcon name="spark" />{{ isPending ? '찾는 중…' : '추천받기' }}
      </button>
    </div>
    <AiQuota v-if="isEnabled" :refresh-key="isPending" />
    <ErrorText v-if="message && !fields.text">{{ message }}</ErrorText>
    <div role="status">
      <p v-if="ideas && !purposeId" class="small muted">
        {{ ideas.length ? 'AI의 제안이라 틀릴 수 있습니다. 고른 뒤 추가 요청에서 판정을 확인하세요.'
          : '수집한 목록에 맞는 패키지가 없습니다. 기능을 다르게 적거나 용도로 찾아보세요.' }}
      </p>
    </div>
    <ul v-if="packages.length">
      <li v-for="item in packages" :key="item.normalized_name" class="row">
        <span>
          <strong>{{ item.name }}</strong>
          <span class="small muted reason-text">{{ item.reason || item.summary }}</span>
        </span>
        <button
          class="btn btn--small"
          type="button"
          :disabled="picked.includes(item.normalized_name)"
          :aria-label="`${item.name} 선택`"
          @click="emit('pick', item)"
        >
          <AppIcon :name="picked.includes(item.normalized_name) ? 'check' : 'plus'" :size="18" />
          {{ picked.includes(item.normalized_name) ? '선택됨' : '선택' }}
        </button>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.chip {
  min-height: 44px;
  padding: 0 14px;
  border: 1px solid var(--line-strong);
  border-radius: 22px;
  background: var(--ground);
  color: var(--ink);
  font: 500 15px/1.2 var(--font-sans);
  cursor: pointer;
}

.chip:hover {
  border-color: var(--ink);
}

.chip[aria-pressed='true'] {
  border-color: var(--brand);
  background: var(--brand);
  color: var(--on-brand);
}

.ask {
  display: grid;
  gap: 10px;
}

.row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-block: 10px;
  border-bottom: 1px solid var(--line);
}

.row .btn {
  flex: none;
}

.reason-text {
  display: block;
}

@media (min-width: 768px) {
  .ask {
    grid-template-columns: minmax(0, 1fr) auto;
  }

  .ask .btn {
    align-self: start;
    margin-top: 30px;
  }
}
</style>
