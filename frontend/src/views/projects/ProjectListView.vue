<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { createProject } from '@/api/projects'
import AppIcon from '@/components/AppIcon.vue'
import AppSkeleton from '@/components/AppSkeleton.vue'
import StepFlow from '@/components/StepFlow.vue'
import { useProjectOverviews } from '@/composables/useProjectOverviews'
import { useProjects } from '@/composables/useProjects'
import { showToast } from '@/composables/useToast'
import NextSteps from './NextSteps.vue'
import { savePicked } from './pickedPackages'
import ProjectForm from './ProjectForm.vue'
import ProjectIdeas from './ProjectIdeas.vue'
import ProjectSummaryList from './ProjectSummaryList.vue'

const route = useRoute()
const router = useRouter()
const { projects, isLoading, errorMessage, load } = useProjects()
const { overviews, steps } = useProjectOverviews(projects)
const START_STEPS = [
  { icon: 'plus', title: '프로젝트 만들기', text: '팀이 쓰는 Python 버전과 운영체제를 정합니다.' },
  { icon: 'upload', title: '파일 올리기', text: 'requirements.txt로 취약점을 찾습니다.' },
  { icon: 'users', title: '함께 결정하기', text: '새 패키지는 판정을 보고 팀에서 승인합니다.' },
]
// 다른 화면에서도 /projects?new=1로 만들기 폼을 바로 열 수 있다.
const isCreating = computed(() => route.query.new === '1')
const createSection = ref(null)
const createButton = ref(null)

// 같은 제안을 다시 골라도 채우도록 매번 새 객체를 넘긴다.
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
  showToast('프로젝트를 만들었습니다.')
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
    <div class="page-head">
      <h1 class="h1">내 프로젝트</h1>
      <button
        v-if="!isCreating"
        ref="createButton"
        class="btn btn--main"
        type="button"
        @click="router.push({ name: 'project-list', query: { new: '1' } })"
      >
        <AppIcon name="plus" />새 프로젝트
      </button>
    </div>
    <section v-if="isCreating" ref="createSection" class="section stack">
      <h2 class="h2" tabindex="-1">새 프로젝트</h2>
      <ProjectIdeas @choose="choose" />
      <ProjectForm class="create-form" submit-label="만들기" :save="save" :idea="idea" @cancel="cancel" />
    </section>

    <NextSteps v-if="!isCreating" :steps="steps" show-project />

    <section class="section" aria-label="프로젝트 목록">
      <AppSkeleton v-if="isLoading" kind="cards" :rows="4" />
      <div v-else-if="errorMessage" class="state state--error stack" role="alert">
        <p>{{ errorMessage }}</p>
        <button class="btn" type="button" @click="load">다시 시도</button>
      </div>
      <div v-else-if="!projects.length" class="state empty">
        <p class="lines">
          <strong>아직 프로젝트가 없습니다. </strong>
          <span>새로 만들거나, 팀원에게 내 사용자명을 알려 주고 추가를 부탁하세요. </span>
        </p>
        <StepFlow :steps="START_STEPS" />
        <p v-if="!isCreating">
          <RouterLink class="btn btn--main" :to="{ name: 'project-list', query: { new: '1' } }"><AppIcon name="plus" />첫 프로젝트 만들기</RouterLink>
        </p>
      </div>
      <ProjectSummaryList v-else :projects="projects" :overviews="overviews" />
    </section>
  </section>
</template>

<style scoped>
/* 화면을 열 때 읽을 위치만 옮기는 제목이라 테두리를 그리지 않는다. */
h2[tabindex='-1']:focus-visible {
  outline: none;
}

.empty {
  display: grid;
  gap: 24px;
}

/* 위에 붙어 있는 메뉴에 가리지 않게 한다. */
.create-form {
  margin-top: 12px;
  scroll-margin-top: calc(var(--topbar) + 24px);
}
</style>
