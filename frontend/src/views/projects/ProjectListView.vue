<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { createProject } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import { useProjects } from '@/composables/useProjects'
import { savePicked } from './pickedPackages'
import ProjectForm from './ProjectForm.vue'
import ProjectIdeas from './ProjectIdeas.vue'
import ProjectSummaryList from './ProjectSummaryList.vue'

const route = useRoute()
const router = useRouter()
const { projects, isLoading, errorMessage, load } = useProjects()
// 다른 화면에서도 /projects?new=1로 만들기 폼을 바로 열 수 있다.
const isCreating = computed(() => route.query.new === '1')
const createSection = ref(null)
const createButton = ref(null)

// 같은 예시를 다시 골라도 채우도록 매번 새 객체를 넘긴다.
const idea = ref(null)
const focusForm = () => createSection.value?.querySelector('h2')?.focus()

async function choose(chosen) {
  idea.value = { ...chosen }
  await nextTick()
  const name = createSection.value?.querySelector('input[name="name"]')
  name?.focus({ preventScroll: true })
  name?.form.scrollIntoView({ block: 'start' })
}

async function cancel() {
  idea.value = null
  await router.replace({ name: 'project-list' })
  await nextTick()
  createButton.value?.focus()
}

async function save(values, packages) {
  const { data } = await createProject(values)
  savePicked(data.id, packages)
  // 응답 전에 다른 화면으로 이동했으면 그대로 둔다.
  if (router.currentRoute.value.name === 'project-list') {
    await router.replace({ name: 'project-detail', params: { projectId: data.id } })
  }
}

onMounted(focusForm)
watch(isCreating, focusForm, { flush: 'post' })
</script>

<template>
  <section class="stack">
    <h1 class="h1">프로젝트</h1>
    <p class="muted">팀이 쓰는 패키지를 한곳에서 확인하고, 새 패키지를 넣을지 함께 결정합니다.</p>

    <div v-if="!isCreating" class="actions">
      <button
        ref="createButton"
        class="btn btn--main"
        type="button"
        @click="router.push({ name: 'project-list', query: { new: '1' } })"
      >
        <AppIcon name="plus" />새 프로젝트
      </button>
    </div>
    <section v-else ref="createSection" class="section stack">
      <h2 class="h2" tabindex="-1">새 프로젝트</h2>
      <p class="lines muted">
        <span>예시나 AI의 제안을 고르면 아래 입력란이 채워집니다. </span>
        <span>바로 직접 입력해도 됩니다. </span>
      </p>
      <ProjectIdeas @choose="choose" />
      <ProjectForm class="create-form" submit-label="만들기" :save="save" :idea="idea" @cancel="cancel" />
    </section>

    <section class="section" aria-label="내 프로젝트">
      <p v-if="isLoading" class="state" role="status">프로젝트를 불러오는 중…</p>
      <div v-else-if="errorMessage" class="state state--error stack" role="alert">
        <p>{{ errorMessage }}</p>
        <button class="btn" type="button" @click="load">다시 시도</button>
      </div>
      <p v-else-if="!projects.length" class="lines state">
        <span>아직 프로젝트가 없습니다. </span>
        <span>새로 만들거나, 팀원에게 내 사용자명을 알려 추가해 달라고 하세요. </span>
      </p>
      <ProjectSummaryList v-else :projects="projects" />
    </section>
  </section>
</template>

<style scoped>
/* 화면을 열 때 읽을 위치만 옮기는 제목이라 테두리를 그리지 않는다. */
h2[tabindex='-1']:focus-visible {
  outline: none;
}

/* 위에 붙어 있는 메뉴에 가리지 않게 한다. */
.create-form {
  margin-top: 12px;
  scroll-margin-top: 80px;
}
</style>
