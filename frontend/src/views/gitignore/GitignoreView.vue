<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { parseApiError } from '@/api/errors'
import { buildGitignore, downloadGitignore, listTemplates } from '@/api/gitignore'
import AppIcon from '@/components/AppIcon.vue'
import CodeBlock from '@/components/CodeBlock.vue'
import AppSkeleton from '@/components/AppSkeleton.vue'
import ErrorText from '@/components/ErrorText.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import { saveFile } from '@/composables/saveFile'
import { useSubmit } from '@/composables/useSubmit'
import { showToast } from '@/composables/useToast'
import { useAuthStore } from '@/stores/auth'
import HomeFaq from '@/views/home/HomeFaq.vue'
import ProjectMatch from './ProjectMatch.vue'
import { readPicks, savePicks } from './savedPicks'
import { CATEGORIES, searchTemplates } from './templates'

// 홈과 같은 모양의 FAQ
const QUESTIONS = [
  ['.env.example은 무엇인가요?', '프로젝트에 필요한 환경 변수의 이름만 적은 예시 파일입니다. 값은 비어 있어 Git에 올려 팀원과 함께 봅니다. 복사해 .env를 만들고 실제 값은 .env에만 적으세요.'],
  ['어디에 저장하나요?', 'gitignore.zip의 압축을 풀고 두 파일을 프로젝트 맨 위 폴더에 넣으세요. 이미 .gitignore가 있으면 덮어쓰지 말고 필요한 내용을 합치세요. 점으로 시작하는 파일은 Mac에서 Command+Shift+.을 눌러야 보입니다.'],
  ['가상환경 폴더 이름은 왜 적나요?', '.venv와 venv는 Python 규칙에 이미 들어 있습니다. 다른 이름을 쓴다면 적어야 Git에 올라가지 않습니다. 팀이 한 이름으로 맞추면 편합니다.'],
  ['이미 Git에 올린 파일도 빠지나요?', '아니요. git rm --cached 파일이름 명령을 실행하고 커밋해야 다음부터 빠집니다. 이전 커밋에는 남으므로, 올린 적이 있는 키나 비밀번호는 새로 발급받으세요.'],
]
const authStore = useAuthStore()
const library = ref(null)
const loadError = ref('')
const text = ref('')
const projectId = ref('')
// 고른 순서대로 둔 키
const picked = ref([])
// 프로젝트를 보고 고른 항목의 이유 { 키: 이유 }
const reasons = ref({})
// 프로젝트에서 쓰는, 환경 변수 이름이 정해진 패키지
const packages = ref([])
// 가상환경 폴더 이름
const venv = ref('')
const result = ref(null)
const isEnvShown = ref(false)
const isBuilding = ref(false)
const buildError = ref('')
let latest = 0

const userId = computed(() => authStore.user?.id ?? null)
// 로그인은 했지만 누구인지 아직 모르면 저장한 것을 읽거나 쓰지 않는다.
const isOwnerKnown = computed(() => !authStore.isAuthenticated || userId.value !== null)

const templates = computed(() => library.value?.templates || [])
const byKey = computed(() => Object.fromEntries(templates.value.map((item) => [item.key, item])))
const groups = computed(() =>
  CATEGORIES.map(({ value, label }) => ({
    label,
    items: templates.value.filter((item) => item.category === value && item.is_popular),
  })),
)
const found = computed(() => searchTemplates(templates.value, text.value))
const files = computed(() => (result.value ? [result.value, result.value.env_example] : []))
const shown = computed(() => files.value[isEnvShown.value ? 1 : 0])
const isFull = computed(() => picked.value.length >= (library.value?.max_templates ?? Infinity))

async function load() {
  loadError.value = ''
  try {
    const { data } = await listTemplates()
    library.value = data
    restore()
  } catch (error) {
    loadError.value = parseApiError(error).message
  }
}

function restore() {
  if (!isOwnerKnown.value) return
  const saved = readPicks(userId.value)
  projectId.value = saved.projectId
  reasons.value = saved.reasons
  packages.value = saved.packages
  venv.value = saved.venv
  picked.value = saved.picked.filter((key) => byKey.value[key])
}

function toggle(key) {
  if (picked.value.includes(key)) picked.value = picked.value.filter((item) => item !== key)
  else if (isFull.value) showToast(`${library.value.max_templates}개까지 고를 수 있습니다.`, { failed: true })
  else picked.value = [...picked.value, key]
}

// 찾은 항목이 하나일 때만 Enter로 고른다. 이미 고른 항목은 빼지 않는다.
function pickOnly() {
  if (found.value.length !== 1) return
  const { key } = found.value[0].item
  if (!picked.value.includes(key)) toggle(key)
  text.value = ''
}

// 다른 프로젝트로 바꾸면 앞의 프로젝트를 보고 고른 항목만 빼고, 직접 고른 항목은 남긴다.
function applySuggestion({ templates: items, packages: names }) {
  const manual = picked.value.filter((key) => !(key in reasons.value))
  reasons.value = Object.fromEntries(items.filter(({ key }) => !manual.includes(key)).map(({ key, reason }) => [key, reason]))
  packages.value = names
  picked.value = [...new Set([...items.map(({ key }) => key), ...manual])]
}

function clear() {
  projectId.value = ''
  reasons.value = {}
  packages.value = []
  venv.value = ''
  picked.value = []
}

async function build() {
  const current = ++latest
  buildError.value = ''
  if (!picked.value.length) {
    result.value = null
    isBuilding.value = false
    return
  }
  isBuilding.value = true
  try {
    const { data } = await buildGitignore(picked.value, packages.value, venv.value.trim())
    if (current === latest) result.value = data
  } catch (error) {
    if (current !== latest) return
    // 고른 항목과 다른 내용을 복사하지 않게 지운다.
    result.value = null
    const parsed = parseApiError(error)
    buildError.value = parsed.fields.venv?.join(' ') || parsed.fields.templates?.join(' ') || parsed.message
  } finally {
    if (current === latest) isBuilding.value = false
  }
}

// 따로 내려받으면 브라우저가 이름 앞의 점을 빼므로 zip 하나로 받는다.
const { isPending: isSaving, message: saveError, submit: save } = useSubmit(async () => {
  saveFile((await downloadGitignore(picked.value, packages.value, venv.value.trim())).data, 'gitignore.zip', 'application/zip')
})

watch([picked, venv], build)
watch([projectId, picked, reasons, packages, venv], () => {
  if (!library.value || !isOwnerKnown.value) return
  savePicks(userId.value, {
    projectId: projectId.value, picked: picked.value, reasons: reasons.value, packages: packages.value, venv: venv.value,
  })
})
// 로그아웃하거나 다른 계정으로 바뀌면 앞사람이 고른 것을 지운다.
watch(userId, (id, before) => {
  if (before !== null && id !== before) clear()
})
onMounted(load)
</script>

<template>
  <section class="stack">
    <div class="head">
      <h1 class="h1">.gitignore 만들기</h1>
      <p>프로젝트에 맞는 .gitignore를 만드세요. 운영체제, 언어, 편집기를 고르면 바로 만들어집니다.</p>
      <form class="head__search" role="search" @submit.prevent="pickOnly">
        <label class="sr-only" for="gitignore-search">항목 검색</label>
        <AppIcon name="search" />
        <input
          id="gitignore-search"
          v-model="text"
          class="input"
          type="search"
          maxlength="50"
          autocomplete="off"
          autocapitalize="none"
          spellcheck="false"
          placeholder="운영체제, 언어, 편집기 검색 (예: React, 파이참)"
        />
      </form>
    </div>

    <AppSkeleton v-if="!library && !loadError" kind="rows" />
    <div v-else-if="loadError" class="state state--error stack" role="alert">
      <p>{{ loadError }}</p>
      <button class="btn" type="button" @click="load">다시 시도</button>
    </div>
    <div v-else class="maker">
      <div class="choose stack">
        <ProjectMatch v-if="authStore.isAuthenticated" v-model="projectId" @suggest="applySuggestion" />
        <div class="toggles" role="group" aria-label="AI 코딩 도구">
          <button
            v-if="byKey.agents"
            class="toggle"
            type="button"
            :aria-pressed="picked.includes('agents')"
            @click="toggle('agents')"
          >
            AI 코딩 도구를 써요
          </button>
        </div>
        <div class="field">
          <label for="gitignore-venv">가상환경 폴더 이름</label>
          <input
            id="gitignore-venv"
            v-model.lazy.trim="venv"
            class="input venv"
            maxlength="50"
            autocomplete="off"
            autocapitalize="none"
            spellcheck="false"
            placeholder="예: .venv, myenv"
          />
        </div>

        <div v-if="text.trim()" class="stack">
          <p class="small muted" role="status">
            {{ found.length ? `찾은 항목 ${found.length}개` : `'${text.trim()}'에 맞는 항목이 없습니다. 영어 이름이나 언어 이름으로 찾아보세요.` }}
          </p>
          <div class="toggles">
            <button
              v-for="{ item, alias } in found"
              :key="item.key"
              class="toggle"
              type="button"
              :aria-pressed="picked.includes(item.key)"
              @click="toggle(item.key)"
            >
              {{ item.name }}<span v-if="alias" class="alias">{{ alias }}</span>
            </button>
          </div>
        </div>
        <template v-else>
          <div v-for="group in groups" :key="group.label" class="group" role="group" :aria-label="group.label">
            <h2 class="group__name">{{ group.label }}</h2>
            <div class="toggles">
              <button
                v-for="item in group.items"
                :key="item.key"
                class="toggle"
                type="button"
                :aria-pressed="picked.includes(item.key)"
                @click="toggle(item.key)"
              >
                {{ item.name }}
              </button>
            </div>
          </div>
        </template>
      </div>

      <div class="result stack">
        <div class="page-head">
          <h2 class="h2">고른 항목 {{ picked.length }}개</h2>
          <button v-if="picked.length || projectId" class="btn btn--small btn--text" type="button" @click="clear">모두 지우기</button>
        </div>
        <p v-if="!picked.length" class="state">항목을 고르면 여기에 미리 보여 드립니다.</p>
        <template v-else>
          <ul class="picked">
            <li v-for="key in picked" :key="key">
              <span><strong>{{ byKey[key].name }}</strong><span v-if="reasons[key]" class="small muted reason-text">{{ reasons[key] }}</span></span>
              <button class="remove" type="button" :aria-label="`${byKey[key].name} 빼기`" @click="toggle(key)">
                <AppIcon name="close" />
              </button>
            </li>
            <li class="always"><span><strong>.env와 개인 키</strong><span class="small muted reason-text">항상 포함</span></span></li>
          </ul>
          <ErrorText v-if="buildError">{{ buildError }}</ErrorText>
          <button v-if="buildError" class="btn" type="button" @click="build">다시 시도</button>
          <template v-if="result">
            <div class="actions">
              <button class="btn btn--main btn--cta" type="button" :disabled="isBuilding || isSaving" @click="save">
                <AppIcon name="download" />파일 2개 받기
              </button>
            </div>
            <ErrorText v-if="saveError">{{ saveError }}</ErrorText>
            <div class="tabs" role="group" aria-label="미리 볼 파일">
              <button
                v-for="(file, index) in files"
                :key="file.filename"
                type="button"
                :aria-pressed="isEnvShown === (index === 1)"
                @click="isEnvShown = index === 1"
              >
                {{ file.filename }}
              </button>
            </div>
            <p v-if="isEnvShown" class="small muted">
              <SentenceLines text="필요한 환경 변수 이름만 적고 값은 비운 예시 파일입니다. 팀원이 복사해 .env를 만듭니다." />
            </p>
            <CodeBlock :code="shown.content" :filename="shown.filename" :aria-busy="isBuilding" />
          </template>
          <p v-else-if="isBuilding" class="muted" role="status">만드는 중</p>
        </template>
      </div>
    </div>
    <section v-if="library" class="faq stack" aria-labelledby="gitignore-faq">
      <h2 id="gitignore-faq" class="h2">자주 묻는 질문</h2>
      <HomeFaq :questions="QUESTIONS" />
    </section>
  </section>
</template>

<style scoped>
.head {
  display: grid;
  justify-items: center;
  gap: 16px;
  padding: clamp(24px, 4vw, 48px) 16px;
  border-radius: 16px;
  background: var(--brand-tint);
  text-align: center;
}

.head__search {
  position: relative;
  width: min(100%, 640px);
}

.head__search .app-icon {
  position: absolute;
  top: 50%;
  left: 16px;
  color: var(--ink-2);
  transform: translateY(-50%);
}

.head__search .input {
  width: 100%;
  padding-left: 46px;
  background: var(--ground);
}

.venv {
  max-width: 280px;
}

.faq {
  margin-top: 40px;
  text-align: center;
}

.maker {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 32px;
  margin-top: 12px;
}

.choose,
.group {
  display: grid;
  align-content: start;
}

.choose {
  gap: 24px;
}

.group {
  gap: 10px;
}

.group__name {
  font-size: var(--fs-label);
  font-weight: 600;
}

/* 자주 쓰는 항목은 분류 이름과 작은 칩을 한 줄씩 나란히 둔다. */
.group .toggle {
  min-height: 40px;
  padding: 0 12px;
  font-size: var(--fs-small);
}

@media (min-width: 600px) {
  .group {
    grid-template-columns: 8em minmax(0, 1fr);
    align-items: baseline;
    gap: 12px;
    padding-bottom: 16px;
    border-bottom: 1px solid var(--line);
  }
}

.alias {
  margin-left: 8px;
  font-size: var(--fs-small);
  opacity: 0.8;
}

.picked li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  border-bottom: 1px solid var(--line);
}

.always {
  min-height: 44px;
}

.reason-text {
  margin-left: 10px;
}

.remove {
  display: inline-flex;
  flex: none;
  align-items: center;
  justify-content: center;
  width: 44px;
  height: 44px;
  border: 0;
  background: none;
  color: var(--ink-2);
  cursor: pointer;
}

.remove:hover {
  color: var(--ink);
}

@media (min-width: 1012px) {
  .maker {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 56px;
  }
}
</style>
