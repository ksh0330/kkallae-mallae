<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { aiUsage, refreshAiUsage } from '@/api/ai'
import { createProject, readPyproject, uploadDependencyFile } from '@/api/projects'
import FileDropZone from '@/components/FileDropZone.vue'
import AppIcon from '@/components/AppIcon.vue'
import AppSkeleton from '@/components/AppSkeleton.vue'
import BackLink from '@/components/BackLink.vue'
import StepFlow from '@/components/StepFlow.vue'
import { useProjectOverviews } from '@/composables/useProjectOverviews'
import { useProjects } from '@/composables/useProjects'
import { showToast } from '@/composables/useToast'
import NextSteps from './NextSteps.vue'
import { FILE_HINT, findFileProblem } from './dependencyFile'
import ProjectForm from './ProjectForm.vue'
import ProjectIdeas from './ProjectIdeas.vue'
import { readProjectInfo } from './projectInfo'
import ProjectSummaryList from './ProjectSummaryList.vue'

const route = useRoute()
// AI가 꺼져 있으면 제안 버튼이 없으므로 안내를 바꾼다.
refreshAiUsage()
const router = useRouter()
const { projects, isLoading, errorMessage, load } = useProjects()
const { overviews, steps } = useProjectOverviews(projects)
const START_STEPS = [
  { icon: 'upload', title: '의존성 파일', text: '새로 만들거나 쓰던 파일을 올립니다.' },
  { icon: 'search', title: '분석', text: '알려진 취약점을 찾습니다.' },
  { icon: 'alert', title: '취약점 대응', text: '변경할 버전을 적용하거나 승인을 요청합니다.' },
]
const FIRST_STEP = [{
  key: 'create', kind: 'create', icon: 'plus', title: '첫 프로젝트 만들기',
  text: '혼자서도, 팀으로도 쓸 수 있습니다.',
  button: '프로젝트 만들기', to: { name: 'project-list', query: { new: '1' } },
}]
// 다른 화면에서도 /projects?new=1로 만들기 폼을 바로 열 수 있다.
const isCreating = computed(() => route.query.new === '1')
// 처음에 새 프로젝트인지 쓰던 프로젝트인지 고른다.
const kind = computed(() => (isCreating.value && ['new', 'existing'].includes(route.query.kind) ? route.query.kind : ''))
const KINDS = [
  { value: 'new', icon: 'spark', title: '새 프로젝트', text: '아이디어와 패키지를 고르면 의존성 파일을 만듭니다.' },
  { value: 'existing', icon: 'upload', title: '기존 프로젝트', text: '기존 의존성 파일을 올리면 정보가 자동으로 입력됩니다.' },
]
const pickKind = (value) => router.push({ name: 'project-list', query: { new: '1', ...(value && { kind: value }) } })

const file = ref(null)
const prefill = ref(null)
watch(file, async (next) => {
  if (!next || findFileProblem(next)) return
  const info = readProjectInfo(next.name, await next.text())
  // pyproject.toml의 Python 버전은 서버가 실제로 있는 버전으로 골라 준다.
  if (next.name.toLowerCase() === 'pyproject.toml') {
    try {
      const { data } = await readPyproject(next)
      for (const key of Object.keys(info)) info[key] = data[key] || info[key]
    } catch {
      // 직접 읽은 값을 쓴다.
    }
  }
  if (file.value === next) prefill.value = info
})
watch(kind, () => {
  file.value = null
  prefill.value = null
  idea.value = null
})
const blocked = computed(() => {
  if (kind.value !== 'existing') return ''
  return !file.value || findFileProblem(file.value) ? '의존성 파일을 먼저 올려 주세요.' : ''
})

const createSection = ref(null)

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

async function save(values, packages) {
  const upload = kind.value === 'existing'
    ? file.value
    : packages.length
      ? new File([`${packages.map((item) => item.requirement).join('\n')}\n`], 'requirements.txt', { type: 'text/plain' })
      : null
  const { data } = await createProject({ ...values, kind: kind.value })
  let notice = '프로젝트를 만들었습니다.'
  if (upload) {
    try {
      await uploadDependencyFile(data.id, upload)
    } catch {
      notice = '프로젝트는 만들었지만 의존성 파일을 저장하지 못했습니다. 첫 단계에서 다시 올려 주세요.'
    }
  }
  showToast(notice)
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
    <BackLink v-if="isCreating" :to="kind ? { name: 'project-list', query: { new: '1' } } : { name: 'project-list' }">
      {{ kind ? '다시 고르기' : '프로젝트 목록' }}
    </BackLink>
    <div v-if="!isCreating" class="page-head">
      <h1 class="h1">내 프로젝트</h1>
      <button
        v-if="!isCreating && projects.length"
        class="btn"
        type="button"
        @click="router.push({ name: 'project-list', query: { new: '1' } })"
      >
        <AppIcon name="plus" />새 프로젝트
      </button>
    </div>
    <section v-if="isCreating" ref="createSection" class="section stack" :class="{ choose: !kind }">
      <h2 class="h2" tabindex="-1">{{ KINDS.find(({ value }) => value === kind)?.title ?? '어떤 프로젝트인가요?' }}</h2>
      <template v-if="!kind">
        <div class="kinds">
          <button v-for="item in KINDS" :key="item.value" class="kind" type="button" @click="pickKind(item.value)">
            <AppIcon :name="item.icon" :size="28" />
            <strong>{{ item.title }}</strong>
            <span class="small muted">{{ item.text }}</span>
          </button>
        </div>
      </template>
      <template v-else>
        <template v-if="kind === 'new'">
          <p v-if="aiUsage && !aiUsage.enabled" class="small muted">
            이름과 설명을 직접 적고 쓸 패키지를 고르세요.
            <template v-if="aiUsage.own_key_enabled"><RouterLink :to="{ name: 'account' }">내 AI 키를 등록하면</RouterLink> 제안을 받을 수 있습니다.</template>
          </p>
          <p v-else class="small muted">만들 서비스를 적어 제안을 받거나, 아래에 직접 적고 쓸 패키지를 고르세요.</p>
          <ProjectIdeas @choose="choose" />
        </template>
        <template v-else>
          <p class="small muted">쓰는 의존성 파일을 먼저 올리세요. 파일에 적힌 이름, 설명, Python 버전은 자동으로 채웁니다.</p>
          <FileDropZone v-model="file" label="requirements.txt, pyproject.toml, uv.lock 등" :hint="FILE_HINT" :check="findFileProblem" />
        </template>
        <ProjectForm
          :key="kind"
          class="create-form"
          submit-label="프로젝트 만들기"
          :save="save"
          :idea="idea"
          :prefill="prefill"
          :blocked="blocked"
          :pickable="kind === 'new'"
        />
      </template>
    </section>

    <NextSteps v-if="!isCreating" :steps="steps" show-project />

    <section v-if="!isCreating" class="section" aria-label="프로젝트 목록">
      <AppSkeleton v-if="isLoading" kind="cards" :rows="4" />
      <div v-else-if="errorMessage" class="state state--error stack" role="alert">
        <p>{{ errorMessage }}</p>
        <button class="btn" type="button" @click="load">다시 시도</button>
      </div>
      <div v-else-if="!projects.length" class="empty">
        <NextSteps :steps="FIRST_STEP" />
        <h2 class="h2">프로젝트 진행 순서</h2>
        <StepFlow :steps="START_STEPS" />
        <p class="small muted">이미 있는 프로젝트에 들어가려면 팀원에게 내 사용자명을 알려 주고 추가를 부탁하세요.</p>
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

/* 처음 고르는 화면은 상하좌우 가운데에 둔다. */
.choose {
  justify-content: center;
  width: min(100%, 720px);
  min-height: calc(100vh - 250px);
  border-top: 0;
  margin-inline: auto;
  text-align: center;
}

.choose .kind {
  justify-items: center;
  text-align: center;
}

.kinds {
  display: grid;
  gap: 16px;
}

.kind {
  display: grid;
  gap: 8px;
  justify-items: start;
  padding: 24px;
  border: 2px solid var(--line);
  border-radius: var(--radius);
  background: var(--ground);
  color: var(--ink);
  font: inherit;
  text-align: left;
  cursor: pointer;
}

.kind:hover {
  border-color: var(--brand);
  background: var(--brand-tint);
}

.kind strong {
  font-size: var(--fs-lead);
}

.kind .app-icon {
  color: var(--brand);
}

@media (min-width: 768px) {
  .kinds {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

/* 위에 붙어 있는 메뉴에 가리지 않게 한다. */
.create-form {
  margin-top: 12px;
  scroll-margin-top: calc(var(--topbar) + 24px);
}
</style>
