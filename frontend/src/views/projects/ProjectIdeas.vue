<script setup>
import { computed, onMounted, ref } from 'vue'
import { getPersonalBasis, isExplanationEnabled, suggestPersonalProjects, suggestProjects } from '@/api/ai'
import AiQuota from '@/components/AiQuota.vue'
import AppIcon from '@/components/AppIcon.vue'
import FormField from '@/components/FormField.vue'
import TaskProgress from '@/components/TaskProgress.vue'
import { useSubmit } from '@/composables/useSubmit'
import { STARTER_IDEAS } from './starterIdeas'

// AI의 제안을 고르면 아래 만들기 폼을 채운다. 고르지 않고 직접 써도 된다.
const emit = defineEmits(['choose'])

const isEnabled = ref(false)
const text = ref('')
const ideas = ref([])
// 맞춤 추천의 근거. 받지 못하면 직접 적는 제안만 보여준다.
const basis = ref(null)
const interests = ref([])
const interestKey = computed(() => [...interests.value].sort().join())
const isPersonal = ref(false)
// 근거가 같으면 답도 같으므로 다시 누르지 못하게 한다.
const answeredKey = ref(null)

// 관심 분야를 고르면 그것으로, 아니면 내 프로젝트로 추천한다.
const { isPending, message, fields, submit } = useSubmit(async (personal, picked = true) => {
  isPersonal.value = personal
  const key = picked ? interestKey.value : ''
  const { data } = await (personal ? suggestPersonalProjects(picked ? interests.value : []) : suggestProjects(text.value))
  ideas.value = data.ideas
  answeredKey.value = personal ? key : null
})

const MAX_INTERESTS = 6
function toggle(name) {
  if (!interests.value.includes(name) && interests.value.length >= MAX_INTERESTS) return
  interests.value = interests.value.includes(name)
    ? interests.value.filter((other) => other !== name)
    : [...interests.value, name]
}

onMounted(async () => {
  isEnabled.value = await isExplanationEnabled()
  if (!isEnabled.value) return
  try {
    basis.value = (await getPersonalBasis()).data
  } catch {
    // 맞춤 추천이 없어도 직접 적거나 입력할 수 있다.
  }
})
</script>

<template>
  <section class="stack" aria-label="바로 시작하기">
    <h3 class="sub">바로 시작하기</h3>
    <ul class="starters">
      <li v-for="item in STARTER_IDEAS" :key="item.name">
        <button class="starter" type="button" @click="emit('choose', item)">
          <span class="small why">{{ item.theme }}</span>
          <strong>{{ item.name }}</strong>
          <span class="small muted">{{ item.description }}</span>
        </button>
      </li>
    </ul>
  </section>
  <div v-if="isEnabled" class="stack ideas">
    <form class="ask" @submit.prevent="submit(false)">
      <FormField
        v-model="text"
        label="어떤 서비스를 만드나요?"
        name="idea"
        placeholder="예: 동네 빵집 재고를 관리하고 내일 만들 양을 알려 주는 서비스"
        maxlength="500"
        autocomplete="off"
        required
        :check="(value) => (value.length < 2 ? '2자 이상 입력해 주세요.' : '')"
        :errors="fields.text"
      />
      <button class="btn btn--main" type="submit" :disabled="isPending">
        <span v-if="isPending && !isPersonal" class="spinner" aria-hidden="true" /><AppIcon v-else name="spark" />{{ isPending && !isPersonal ? '제안을 만드는 중' : '제안받기' }}
      </button>
    </form>
    <div v-if="basis" class="stack">
      <template v-if="basis.projects.length">
        <button class="btn" type="button" :disabled="isPending || answeredKey === ''" @click="submit(true, false)">
          <span v-if="isPending && isPersonal" class="spinner" aria-hidden="true" /><AppIcon v-else name="spark" />{{ isPending && isPersonal ? '추천을 만드는 중' : '내 프로젝트에 맞는 아이디어 추천받기' }}
        </button>
        <p v-if="answeredKey === ''" class="small muted">내 프로젝트를 바탕으로 한 추천은 이미 받았습니다. 관심 분야로도 받을 수 있습니다.</p>
        <details class="more small">
          <summary>AI에 보내는 정보</summary>
          <p class="lines muted">
            <span>최근 프로젝트 {{ basis.projects.length }}개의 이름, 설명, 패키지를 보냅니다. </span>
            <span>{{ basis.projects.join(', ') }}</span>
          </p>
        </details>
      </template>
      <details>
        <summary>관심 분야로 프로젝트 아이디어 추천받기</summary>
        <div class="stack">
          <p class="small muted">최대 {{ MAX_INTERESTS }}개까지 고를 수 있습니다. {{ interests.length }}/{{ MAX_INTERESTS }}</p>
          <div class="chips" role="group" aria-label="관심 분야">
            <button
              v-for="name in basis.interests"
              :key="name"
              class="chip"
              type="button"
              :aria-pressed="interests.includes(name)"
              :disabled="!interests.includes(name) && interests.length >= MAX_INTERESTS"
              @click="toggle(name)"
            >
              {{ name }}
            </button>
          </div>
          <button
            class="btn"
            type="button"
            :disabled="isPending || !interests.length || answeredKey === interestKey"
            @click="submit(true)"
          >
            <span v-if="isPending && isPersonal" class="spinner" aria-hidden="true" /><AppIcon v-else name="spark" />{{ isPending && isPersonal ? '추천을 만드는 중' : '추천받기' }}
          </button>
        </div>
      </details>
    </div>
    <AiQuota :refresh-key="isPending" />
    <TaskProgress
      :pending="isPending"
      :title="isPersonal ? 'AI가 맞춤 추천을 만드는 중' : 'AI가 제안을 만드는 중'"
      :steps="[isPersonal ? '내 프로젝트나 관심 분야 읽기' : '적은 서비스 설명 읽기', '이름, 주요 기능, 패키지 제안하기']"
      :error="fields.text ? '' : message"
      @retry="submit(isPersonal)"
    >
      <p class="small muted">기다리면서 아래에 직접 입력할 수 있습니다.</p>
    </TaskProgress>

    <section v-if="ideas.length" class="stack" aria-label="AI의 제안">
      <h3 class="sub">AI의 제안</h3>
      <ul class="cards">
        <li v-for="(idea, index) in ideas.slice(0, 3)" :key="index" class="card stack">
          <strong>{{ idea.name }}</strong>
          <p v-if="idea.why" class="small why">{{ idea.why }}</p>
          <p class="small">{{ idea.description }}</p>
          <template v-if="idea.features.length">
            <p class="small part">주요 기능</p>
            <ol class="small features">
              <li v-for="(feature, order) in idea.features" :key="feature">
                <span class="features__order" aria-hidden="true">{{ order + 1 }}</span>{{ feature }}
              </li>
            </ol>
          </template>
          <template v-if="idea.packages.length">
            <p class="small part">쓸 패키지</p>
            <ul class="info-tags">
              <li v-for="item in idea.packages" :key="item.name" class="info-tag">{{ item.name }}</li>
            </ul>
          </template>
          <button class="btn" type="button" :aria-label="`${idea.name} 제안으로 채우기`" @click="emit('choose', idea)">
            이 제안 사용하기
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

.starters {
  display: grid;
  gap: 12px;
}

.starter {
  display: grid;
  align-content: start;
  gap: 4px;
  width: 100%;
  height: 100%;
  padding: 16px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--ground);
  color: var(--ink);
  font: inherit;
  text-align: left;
  cursor: pointer;
}

.starter:hover {
  border-color: var(--brand);
  background: var(--brand-tint);
}

.sub {
  margin: 0;
  font-size: var(--fs-body);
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

.why {
  color: var(--brand);
}

summary {
  padding-block: 10px;
  font-weight: 600;
  cursor: pointer;
}

.part {
  margin-bottom: -6px;
  color: var(--ink-2);
  font-weight: 700;
}

.features {
  display: grid;
  gap: 6px;
  padding: 0;
  list-style: none;
}

.features li {
  display: flex;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 8px;
  background: var(--brand-tint);
}

.features__order {
  flex: none;
  color: var(--brand);
  font-weight: 800;
}

@media (min-width: 768px) {
  /* 제안이 몇 개든 줄마다 아래 입력란과 너비를 맞춘다. */
  .cards {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .starters {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }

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
