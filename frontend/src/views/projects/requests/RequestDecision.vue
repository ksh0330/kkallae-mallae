<script setup>
import { computed, ref, watch } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import FormField from '@/components/FormField.vue'
import { useSubmit } from '@/composables/useSubmit'

const props = defineProps({
  request: { type: Object, required: true },
  // 처리 중에 이 화면을 닫아도 결과가 반영되도록 목록 화면의 함수를 받는다.
  decide: { type: Function, required: true },
})

const note = ref('')
// 누른 버튼에만 기다리는 표시를 한다.
const pressed = ref('')
const sending = computed(() => (isPending.value ? pressed.value : ''))
const { isPending, message, fields, submit } = useSubmit((status) => {
  pressed.value = status
  return props.decide(props.request.id, { status, decision_note: note.value })
})
// 사유를 적기 시작하면 앞의 안내를 지운다.
watch(note, () => {
  message.value = ''
  delete fields.value.decision_note
})
</script>

<template>
  <form class="stack" @submit.prevent="submit($event.submitter.value)">
    <p v-if="request.can_approve && request.verdict_detail?.resolved_version" class="small">
      확인한 버전: <strong>{{ request.verdict_detail.resolved_version }}</strong>
    </p>
    <FormField
      v-model="note"
      label="메모 (거절할 때 필수)"
      name="decision_note"
      rows="1"
      maxlength="1000"
      multiline
      :errors="fields.decision_note"
    />
    <p v-if="request.verdict === 'block'" class="small">차단된 요청은 거절만 할 수 있습니다.</p>
    <p v-else-if="!request.can_approve" class="small">
      내가 올린 요청은 다른 팀원만 승인할 수 있습니다.
    </p>
    <p v-else-if="request.verdict === 'unknown'" class="small">
      확인하지 못한 항목이 있습니다. 승인하기 전에 이유를 살펴보세요.
    </p>
    <ErrorText v-if="message">{{ message }}</ErrorText>
    <div class="actions actions--end">
      <span class="extra"><slot /></span>
      <button class="btn btn--danger" type="submit" value="rejected" :disabled="isPending">
        <span v-if="sending === 'rejected'" class="spinner" aria-hidden="true" /><AppIcon v-else name="close" />거절
      </button>
      <button
        v-if="request.can_approve"
        class="btn btn--main"
        type="submit"
        value="approved"
        :disabled="isPending"
      >
        <span v-if="sending === 'approved'" class="spinner" aria-hidden="true" /><AppIcon v-else name="check" />{{ request.verdict === 'unknown' ? '미확인 상태로 승인' : '승인' }}
      </button>
    </div>
  </form>
</template>

<style scoped>
.extra { margin-right: auto; }
</style>
