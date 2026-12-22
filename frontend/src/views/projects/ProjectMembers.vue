<script setup>
import { ref } from 'vue'
import { addMember } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useSubmit } from '@/composables/useSubmit'

const props = defineProps({
  projectId: { type: String, required: true },
  members: { type: Array, required: true },
  canAdd: { type: Boolean, required: true },
})
const emit = defineEmits(['added'])

const username = ref('')
const addedName = ref('')
const { isPending, message, fields, submit } = useSubmit(async () => {
  addedName.value = ''
  const { data } = await addMember(props.projectId, username.value)
  addedName.value = data.user.username
  username.value = ''
  emit('added', data)
})
</script>

<template>
  <section class="section stack">
    <h2 class="h2">팀원</h2>
    <ul class="member-list">
      <li v-for="member in members" :key="member.user.id">
        {{ member.user.username }}
        <span class="small muted">{{ member.role === 'owner' ? '소유자' : '팀원' }}</span>
      </li>
    </ul>

    <form v-if="canAdd" class="stack" @submit.prevent="submit()">
      <FormField
        v-model="username"
        label="추가할 팀원의 사용자명"
        name="username"
        autocomplete="off"
        autocapitalize="none"
        maxlength="150"
        required
        :errors="fields.username"
      />
      <ErrorText v-if="message && !fields.username">{{ message }}</ErrorText>
      <p v-if="addedName" role="status">{{ addedName }} 님을 추가했습니다.</p>
      <div class="actions">
        <button class="btn" type="submit" :disabled="isPending">
          <AppIcon name="plus" />{{ isPending ? '추가 중…' : '팀원 추가' }}
        </button>
      </div>
    </form>
  </section>
</template>

<style scoped>
.member-list {
  overflow-wrap: anywhere;
}
</style>
