<script setup>
import { nextTick, ref } from 'vue'
import { useRouter } from 'vue-router'
import { deleteProject } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import { useSubmit } from '@/composables/useSubmit'

const props = defineProps({
  project: { type: Object, required: true },
})

const router = useRouter()
const isConfirming = ref(false)
const cancelButton = ref(null)
const openButton = ref(null)
const { isPending, message, submit } = useSubmit(async () => {
  const { id } = props.project
  await deleteProject(id)
  // 응답 전에 다른 화면으로 이동했으면 그대로 둔다.
  if (router.currentRoute.value.params.projectId === String(id)) {
    await router.replace({ name: 'project-list' })
  }
})

async function open() {
  isConfirming.value = true
  await nextTick()
  cancelButton.value.focus()
}

async function cancel() {
  isConfirming.value = false
  await nextTick()
  openButton.value.focus()
}
</script>

<template>
  <section class="section stack">
    <h2 class="h2">프로젝트 삭제</h2>
    <div v-if="!isConfirming" class="actions">
      <button ref="openButton" class="btn" type="button" @click="open"><AppIcon name="trash" />프로젝트 삭제</button>
    </div>
    <div v-else class="panel stack" role="group" aria-labelledby="delete-question">
      <p id="delete-question" class="lines">
        <span>‘{{ project.name }}’ 프로젝트를 삭제할까요? </span>
        <span>팀원 목록과 등록한 파일도 함께 지워지고, 되돌릴 수 없습니다. </span>
      </p>
      <ErrorText v-if="message">{{ message }}</ErrorText>
      <div class="actions actions--end">
        <button ref="cancelButton" class="btn" type="button" :disabled="isPending" @click="cancel">
          취소
        </button>
        <button class="btn btn--danger" type="button" :disabled="isPending" @click="submit()">
          {{ isPending ? '삭제 중…' : '삭제하기' }}
        </button>
      </div>
    </div>
  </section>
</template>
