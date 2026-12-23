<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import { parseApiError } from '@/api/errors'
import { addMember, searchMemberCandidates } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useSubmit } from '@/composables/useSubmit'
import { showToast } from '@/composables/useToast'

const props = defineProps({
  projectId: { type: String, required: true },
  members: { type: Array, required: true },
  canAdd: { type: Boolean, required: true },
})
const emit = defineEmits(['added'])

const MIN_LENGTH = 2
const SEARCH_DELAY = 300

const query = ref('')
// 아직 찾지 않았으면 null
const candidates = ref(null)
const searchError = ref('')
let timer
let latestSearch = 0

const checkQuery = (value) => ([...value].length < MIN_LENGTH ? `${MIN_LENGTH}자 이상 입력해 주세요.` : '')

async function search() {
  clearTimeout(timer)
  const current = ++latestSearch
  const q = query.value.trim()
  searchError.value = ''
  if (!q || checkQuery(q)) {
    candidates.value = null
    return
  }
  try {
    const { data } = await searchMemberCandidates(props.projectId, q)
    if (current === latestSearch) candidates.value = data
  } catch (error) {
    if (current !== latestSearch) return
    candidates.value = null
    searchError.value = parseApiError(error).message
  }
}

watch(query, (value) => {
  clearTimeout(timer)
  timer = setTimeout(search, SEARCH_DELAY)
})
onBeforeUnmount(() => clearTimeout(timer))

const { isPending, message, submit } = useSubmit(async (username) => {
  const { data } = await addMember(props.projectId, username)
  query.value = ''
  candidates.value = null
  showToast(`${data.user.username} 님을 초대했습니다.`)
  emit('added', data)
})
</script>

<template>
  <section class="section stack">
    <h2 class="h2">팀원</h2>
    <ul class="member-list">
      <li v-for="member in members" :key="member.user.id" class="member">
        <AppIcon name="user" />
        <span>{{ member.user.username }}</span>
        <span class="info-tag">{{ member.role === 'owner' ? '소유자' : '팀원' }}</span>
      </li>
    </ul>

    <form v-if="canAdd" class="stack" role="search" @submit.prevent="search">
      <div class="invite">
        <FormField
          v-model="query"
          label="팀원 초대"
          name="member"
          placeholder="사용자명 또는 이메일"
          autocomplete="off"
          autocapitalize="none"
          spellcheck="false"
          maxlength="254"
          :check="checkQuery"
        />
        <button class="btn" type="submit"><AppIcon name="search" />찾기</button>
      </div>
      <ErrorText v-if="searchError">{{ searchError }}</ErrorText>
      <div role="status">
        <p v-if="candidates && !candidates.length" class="lines small">
          <span>추가할 수 있는 사용자가 없습니다. </span>
          <span>이미 팀원인지 확인하세요. </span>
          <span>이메일은 전체 주소를 입력해야 합니다. </span>
        </p>
      </div>
      <ul v-if="candidates?.length" aria-label="찾은 사용자">
        <li v-for="candidate in candidates" :key="candidate.id" class="candidate">
          <span>{{ candidate.username }}</span>
          <button
            class="btn btn--small"
            type="button"
            :aria-label="`${candidate.username} 초대`"
            :disabled="isPending"
            @click="submit(candidate.username)"
          >
            <AppIcon name="plus" :size="18" />초대
          </button>
        </li>
      </ul>
      <ErrorText v-if="message">{{ message }}</ErrorText>
    </form>
  </section>
</template>

<style scoped>
.member-list {
  overflow-wrap: anywhere;
}

.member {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-block: 6px;
}

.member .app-icon {
  color: var(--ink-2);
}

.invite {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 10px;
}

/* 입력칸 이름과 틈만큼 내려 입력칸과 윗선을 맞춘다. */
.invite > .btn {
  align-self: start;
  min-height: var(--control);
  margin-top: calc(var(--fs-label) * 1.6 + 6px);
}

@media (min-width: 1012px) {
  .invite > .btn {
    margin-top: calc(var(--fs-label) * 1.6 + 8px);
  }
}

.candidate {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-block: 8px;
  border-bottom: 1px solid var(--line);
  overflow-wrap: anywhere;
}
</style>
