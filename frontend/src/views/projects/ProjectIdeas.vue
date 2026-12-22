<script setup>
import { onMounted, ref } from 'vue'
import { isExplanationEnabled, suggestProjects } from '@/api/ai'
import { getStarters } from '@/api/projects'
import AiQuota from '@/components/AiQuota.vue'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useSubmit } from '@/composables/useSubmit'

// 예시나 AI의 제안을 고르면 아래 만들기 폼을 채운다. 고르지 않고 직접 써도 된다.
const emit = defineEmits(['choose'])

const examples = ref([])
const isEnabled = ref(false)
const text = ref('')
const ideas = ref([])
const { isPending, message, fields, submit } = useSubmit(async () => {
  const { data } = await suggestProjects(text.value)
  ideas.value = data.ideas
})

onMounted(async () => {
  isExplanationEnabled().then((value) => (isEnabled.value = value))
  try {
    examples.value = (await getStarters()).projects
  } catch {
    // 예시를 받지 못해도 직접 입력할 수 있다.
  }
})
</script>

<template>
  <div class="stack ideas">
    <form v-if="isEnabled" class="ask" @submit.prevent="submit()">
      <FormField
        v-model="text"
        label="만들고 싶은 서비스를 적으면 AI가 제안합니다"
        name="idea"
        placeholder="예: 동네 빵집 재고를 관리하고 내일 만들 양을 알려 주는 서비스"
        maxlength="500"
        autocomplete="off"
        required
        :check="(value) => (value.length < 2 ? '2자 이상 입력해 주세요.' : '')"
        :errors="fields.text"
      />
      <button class="btn btn--main" type="submit" :disabled="isPending">
        <AppIcon name="spark" />{{ isPending ? '제안을 만드는 중…' : '제안받기' }}
      </button>
    </form>
    <AiQuota v-if="isEnabled" :refresh-key="isPending" />
    <p v-if="isPending" class="lines small muted" role="status">
      <span>10초 정도 걸립니다. </span>
      <span>기다리는 동안 아래 예시를 펼쳐 골라도 됩니다. </span>
    </p>
    <ErrorText v-if="message && !fields.text">{{ message }}</ErrorText>

    <section v-if="ideas.length" class="stack" aria-label="AI의 제안">
      <h3 class="sub">AI의 제안 {{ ideas.length }}개</h3>
      <ul class="cards">
        <li v-for="(idea, index) in ideas" :key="index" class="card stack">
          <strong>{{ idea.name }}</strong>
          <p class="small">{{ idea.description }}</p>
          <ul class="small muted features">
            <li v-for="feature in idea.features" :key="feature">{{ feature }}</li>
          </ul>
          <p v-if="idea.packages.length" class="small">패키지: {{ idea.packages.map((item) => item.name).join(', ') }}</p>
          <button class="btn" type="button" :aria-label="`${idea.name} 제안으로 채우기`" @click="emit('choose', idea)">
            이 제안으로 채우기
          </button>
        </li>
      </ul>
    </section>

    <details v-if="examples.length">
      <summary>예시 {{ examples.length }}개에서 고르기</summary>
      <ul class="cards">
        <li v-for="example in examples" :key="example.id">
          <button class="example" type="button" @click="emit('choose', example)">
            <strong>{{ example.domain }}</strong>
            <span class="small muted">{{ example.description }}</span>
          </button>
        </li>
      </ul>
    </details>
  </div>
</template>

<style scoped>
.ideas {
  gap: 20px;
}

.ask {
  display: grid;
  gap: 10px;
}

.sub {
  margin: 0;
  font-size: 16px;
}

summary {
  padding-block: 10px;
  font-weight: 600;
  cursor: pointer;
}

.cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 260px), 1fr));
  gap: 12px;
}

.card,
.example {
  width: 100%;
  height: 100%;
  padding: 16px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--ground);
}

.card .btn {
  margin-top: auto;
}

.features {
  padding-left: 1.2em;
  list-style: disc;
}

.example {
  display: flex;
  flex-direction: column;
  gap: 4px;
  color: var(--ink);
  font: inherit;
  text-align: left;
  cursor: pointer;
}

.example .small {
  display: -webkit-box;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.example:hover {
  border-color: var(--brand);
  background: var(--brand-tint);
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
