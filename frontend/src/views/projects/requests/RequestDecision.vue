<script setup>
import { ref } from 'vue'
import { decidePackageRequest } from '@/api/projects'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useSubmit } from '@/composables/useSubmit'

const props = defineProps({
  projectId: { type: String, required: true },
  request: { type: Object, required: true },
})
const emit = defineEmits(['decided', 'conflict'])

const note = ref('')
const { isPending, message, fields, submit } = useSubmit(async (status) => {
  try {
    const { data } = await decidePackageRequest(props.projectId, props.request.id, {
      status,
      decision_note: note.value,
    })
    emit('decided', data)
  } catch (error) {
    // 다른 팀원이 먼저 처리했을 수 있으므로 최신 상태를 다시 불러오게 한다.
    if (error.response?.status === 409) emit('conflict')
    throw error
  }
})
</script>

<template>
  <form class="stack" @submit.prevent>
    <FormField
      v-model="note"
      label="결정 메모"
      name="decision_note"
      hint="거절할 때는 꼭 입력하세요."
      rows="2"
      maxlength="1000"
      multiline
      :errors="fields.decision_note"
    />
    <p v-if="request.verdict === 'block'" class="small">차단된 요청은 거절만 할 수 있습니다.</p>
    <p v-else-if="!request.can_approve" class="small">
      내가 올린 요청은 다른 팀원이 승인해야 합니다.
    </p>
    <p v-else-if="request.verdict === 'unknown'" class="small">
      확인하지 못한 항목이 있는 상태로 승인하게 됩니다.
    </p>
    <ErrorText v-if="message">{{ message }}</ErrorText>
    <div class="actions">
      <button class="btn" type="button" :disabled="isPending" @click="submit('rejected')">거절</button>
      <button
        v-if="request.can_approve"
        class="btn btn--main"
        type="button"
        :disabled="isPending"
        @click="submit('approved')"
      >
        {{ request.verdict === 'unknown' ? '미확인 상태로 승인' : '승인' }}
      </button>
    </div>
  </form>
</template>
