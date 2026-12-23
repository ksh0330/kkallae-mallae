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
import EnvNames from './EnvNames.vue'
import ProjectMatch from './ProjectMatch.vue'
import TemplateSearch from './TemplateSearch.vue'
import { readPicks, savePicks } from './savedPicks'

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
const projectId = ref('')
// 고른 순서대로 둔 키
const picked = ref([])
// 프로젝트를 보고 고른 항목의 이유 { 키: 이유 }
const reasons = ref({})
// 프로젝트에서 쓰는, 환경 변수 이름이 정해진 패키지
const packages = ref([])
// 가상환경 폴더 이름. 입력 중인 값(venvText)은 Enter나 "적용"을 눌러야 반영한다.
const venv = ref('')
const venvText = ref('')
// 환경 변수: 고른 서비스의 패키지 이름, 직접 더한 이름, 뺀 이름
const presets = ref([])
const envAdd = ref([])
const envRemove = ref([])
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
const files = computed(() => (result.value ? [result.value, result.value.env_example] : []))
const shown = computed(() => files.value[isEnvShown.value ? 1 : 0])
const isFull = computed(() => picked.value.length >= (library.value?.max_templates ?? Infinity))
const options = computed(() => ({
  keys: picked.value,
  packages: [...new Set([...packages.value, ...presets.value])],
  venv: venv.value,
  envAdd: envAdd.value,
  envRemove: envRemove.value,
}))
// 만들 것이 하나라도 있는지
const hasChoice = computed(() => Boolean(picked.value.length || presets.value.length || envAdd.value.length))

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
  venvText.value = saved.venv
  presets.value = saved.presets
  envAdd.value = saved.envAdd
  envRemove.value = saved.envRemove
  picked.value = saved.picked.filter((key) => byKey.value[key])
}

function toggle(key) {
  if (picked.value.includes(key)) picked.value = picked.value.filter((item) => item !== key)
  else if (isFull.value) showToast(`${library.value.max_templates}개까지 고를 수 있습니다.`, { failed: true })
  else picked.value = [...picked.value, key]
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
  venvText.value = ''
  presets.value = []
  envAdd.value = []
  envRemove.value = []
  picked.value = []
}

const applyVenv = () => (venv.value = venvText.value.trim())

async function build() {
  const current = ++latest
  buildError.value = ''
  if (!hasChoice.value) {
    result.value = null
    isBuilding.value = false
    return
  }
  isBuilding.value = true
  try {
    const { data } = await buildGitignore(options.value)
    if (current === latest) result.value = data
  } catch (error) {
    if (current !== latest) return
    // 고른 항목과 다른 내용을 복사하지 않게 지운다.
    result.value = null
    const parsed = parseApiError(error)
    buildError.value = parsed.fields.venv?.join(' ') || parsed.fields.env_add?.join(' ') || parsed.fields.templates?.join(' ') || parsed.message
  } finally {
    if (current === latest) isBuilding.value = false
  }
}

// 따로 내려받으면 브라우저가 이름 앞의 점을 빼므로 zip 하나로 받는다.
const { isPending: isSaving, message: saveError, submit: save } = useSubmit(async () => {
  saveFile((await downloadGitignore(options.value)).data, 'gitignore.zip', 'application/zip')
})

watch(options, build)
watch([projectId, reasons, options], () => {
  if (!library.value || !isOwnerKnown.value) return
  savePicks(userId.value, {
    projectId: projectId.value, picked: picked.value, reasons: reasons.value, packages: packages.value, venv: venv.value,
      presets: presets.value, envAdd: envAdd.value, envRemove: envRemove.value,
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
      <p>내 프로젝트에 맞춰 한 번에 채우거나, 검색해서 하나씩 더하세요.</p>
      <TemplateSearch v-if="library" class="head__search" :templates="templates" :picked="picked" @toggle="toggle" />
      <ProjectMatch v-if="library && authStore.isAuthenticated" v-model="projectId" class="head__project" @suggest="applySuggestion" />
    </div>

    <AppSkeleton v-if="!library && !loadError" kind="rows" />
    <div v-else-if="loadError" class="state state--error stack" role="alert">
      <p>{{ loadError }}</p>
      <button class="btn" type="button" @click="load">다시 시도</button>
    </div>
    <div v-else class="maker">
      <div class="choose stack">
        <div class="page-head">
          <h2 class="h2">고른 항목 {{ picked.length }}개</h2>
          <button v-if="hasChoice || projectId || venv" class="btn btn--small btn--text" type="button" @click="clear">모두 지우기</button>
        </div>
        <p v-if="!picked.length" class="muted">위에서 검색해 더해 주세요.</p>
        <ul class="picked">
          <li v-for="key in picked" :key="key">
            <span><strong>{{ byKey[key].name }}</strong><span v-if="reasons[key]" class="small muted reason-text">{{ reasons[key] }}</span></span>
            <button class="remove" type="button" :aria-label="`${byKey[key].name} 빼기`" @click="toggle(key)">
              <AppIcon name="close" />
            </button>
          </li>
          <li class="always"><span><strong>.env와 개인 키, .venv, venv</strong><span class="small muted reason-text">항상 포함</span></span></li>
        </ul>
        <form class="field" @submit.prevent="applyVenv">
          <label for="gitignore-venv">가상환경 폴더 이름이 다르면</label>
          <div class="line">
            <input
              id="gitignore-venv"
              v-model="venvText"
              class="input"
              maxlength="50"
              autocomplete="off"
              autocapitalize="none"
              spellcheck="false"
              placeholder="예: myenv"
            />
            <button class="btn" type="submit" :disabled="venvText.trim() === venv">적용</button>
          </div>
          <p v-if="venv" class="small muted" role="status">{{ venv }}/ 폴더를 함께 뺍니다.</p>
        </form>
        <EnvNames
          v-model:presets="presets"
          v-model:added="envAdd"
          v-model:removed="envRemove"
          :names="result?.env_example.names ?? []"
        />
      </div>

      <div class="result stack">
        <p v-if="!hasChoice" class="state">항목을 고르면 여기에 미리 보여 드립니다.</p>
        <template v-else>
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
    <section v-if="library" class="questions stack" aria-labelledby="gitignore-faq">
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
  width: min(100%, 640px);
  text-align: left;
}

.head__project {
  width: min(100%, 360px);
  text-align: left;
}

.line {
  display: flex;
  gap: 8px;
}

.line .btn {
  flex: none;
}

.questions {
  margin-top: 40px;
}

.questions :deep(.faq) {
  width: 100%;
}

.maker {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 32px;
  margin-top: 12px;
}

.choose {
  display: grid;
  align-content: start;
  gap: 24px;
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
