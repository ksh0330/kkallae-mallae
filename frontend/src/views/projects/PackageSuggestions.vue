<script setup>
import { computed, onMounted, ref } from 'vue'
import { isExplanationEnabled, suggestPackages } from '@/api/ai'
import { getStarters } from '@/api/projects'
import AiQuota from '@/components/AiQuota.vue'
import AppIcon from '@/components/AppIcon.vue'
import FormField from '@/components/FormField.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import TaskProgress from '@/components/TaskProgress.vue'
import { useKept } from '@/composables/useKept'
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
const text = useKept(`packages:${props.projectId}:text`, '')
const ideas = useKept(`packages:${props.projectId}:ideas`, null)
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
        class="tab"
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
        <span v-if="isPending" class="spinner" aria-hidden="true" /><AppIcon v-else name="spark" />{{ isPending ? '찾는 중' : '추천받기' }}
      </button>
    </div>
    <AiQuota v-if="isEnabled" :refresh-key="isPending" />
    <TaskProgress
      :pending="isPending"
      title="AI가 패키지를 찾는 중"
      :steps="['적은 기능에 맞는 패키지 고르기', '수집한 목록에 있는지 확인하기']"
      :error="fields.text ? '' : message"
      @retry="ask()"
    />
    <div role="status">
      <p v-if="ideas && !purposeId" class="small muted">
        <SentenceLines
          :text="ideas.length ? 'AI의 제안이라 틀릴 수 있습니다. 추가 요청에서 판정을 확인하세요.'
            : '수집한 목록에 맞는 패키지가 없습니다. 기능을 다르게 적거나 용도로 찾아보세요.'"
        />
      </p>
    </div>
    <ul v-if="packages.length">
      <li v-for="item in packages" :key="item.normalized_name" class="row">
        <span>
          <strong>{{ item.name }}</strong>
          <span class="small muted reason-text"><SentenceLines :text="item.reason || item.summary || ''" /></span>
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
.tab {
  min-height: 40px;
  padding: 0 4px;
  margin-right: 14px;
  border: 0;
  border-bottom: 3px solid transparent;
  background: none;
  color: var(--ink-2);
  font: inherit;
  cursor: pointer;
}

.tab[aria-pressed='true'] {
  border-bottom-color: var(--brand);
  color: var(--brand);
  font-weight: 700;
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
  max-width: 40em;
}

.row .btn:disabled {
  background: #def3f5;
  color: #0b626b;
}

@media (min-width: 768px) {
  .ask {
    grid-template-columns: minmax(0, 1fr) auto;
  }

  .ask .btn {
    align-self: start;
    min-height: var(--control);
    margin-top: calc(var(--fs-label) * 1.6 + 6px);
  }
}

@media (min-width: 1012px) {
  .ask .btn {
    margin-top: calc(var(--fs-label) * 1.6 + 8px);
  }
}
</style>
