<script setup>
import { onMounted, ref } from 'vue'
import { isExplanationEnabled, suggestProjects } from '@/api/ai'
import AiQuota from '@/components/AiQuota.vue'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useSubmit } from '@/composables/useSubmit'

// AI의 제안을 고르면 아래 만들기 폼을 채운다. 고르지 않고 직접 써도 된다.
const emit = defineEmits(['choose'])

const isEnabled = ref(false)
const text = ref('')
const ideas = ref([])
const { isPending, message, fields, submit } = useSubmit(async () => {
  const { data } = await suggestProjects(text.value)
  ideas.value = data.ideas
})

onMounted(async () => {
  isEnabled.value = await isExplanationEnabled()
})
</script>

<template>
  <div v-if="isEnabled" class="stack ideas">
    <p class="lines muted">
      <span>AI의 제안을 고르면 아래 입력란이 채워집니다. </span>
      <span>바로 직접 입력해도 됩니다. </span>
    </p>
    <form class="ask" @submit.prevent="submit()">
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
    <AiQuota :refresh-key="isPending" />
    <p v-if="isPending" class="lines small muted" role="status">
      <span>10초 정도 걸립니다. </span>
      <span>기다리는 동안 아래에 직접 입력해도 됩니다. </span>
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

.cards {
  display: grid;
  gap: 12px;
}

.card {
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

@media (min-width: 768px) {
  /* 제안이 몇 개든 한 줄에 나눠 아래 입력란과 너비를 맞춘다. */
  .cards {
    grid-auto-flow: column;
    grid-auto-columns: minmax(0, 1fr);
  }

  .ask {
    grid-template-columns: minmax(0, 1fr) auto;
  }

  .ask .btn {
    align-self: start;
    margin-top: 30px;
  }
}
</style>
