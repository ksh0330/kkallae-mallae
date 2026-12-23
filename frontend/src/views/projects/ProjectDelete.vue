<script setup>
import { useRouter } from 'vue-router'
import { deleteProject } from '@/api/projects'
import ConfirmDelete from '@/components/ConfirmDelete.vue'
import { showToast } from '@/composables/useToast'

const props = defineProps({
  project: { type: Object, required: true },
})

const router = useRouter()

async function remove() {
  const { id } = props.project
  await deleteProject(id)
  showToast('프로젝트를 삭제했습니다.')
  // 응답 전에 다른 화면으로 이동했으면 그대로 둔다.
  if (router.currentRoute.value.params.projectId === String(id)) {
    await router.replace({ name: 'project-list' })
  }
}
</script>

<template>
  <section class="section stack">
    <h2 class="h2">프로젝트 삭제</h2>
    <div class="actions">
      <ConfirmDelete target="프로젝트" :remove="remove" :phrase="project.name">
        <span>‘{{ project.name }}’ 프로젝트를 삭제할까요? </span>
        <span>팀원 목록과 등록한 파일도 함께 지워집니다. </span>
      </ConfirmDelete>
    </div>
  </section>
</template>
