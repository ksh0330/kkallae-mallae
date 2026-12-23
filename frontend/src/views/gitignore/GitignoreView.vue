<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { parseApiError } from '@/api/errors'
import { buildGitignore, downloadGitignore, listTemplates } from '@/api/gitignore'
import AppIcon from '@/components/AppIcon.vue'
import AppSkeleton from '@/components/AppSkeleton.vue'
import ErrorText from '@/components/ErrorText.vue'
import ExternalLink from '@/components/ExternalLink.vue'
import { saveFile } from '@/composables/saveFile'
import { useSubmit } from '@/composables/useSubmit'
import { showToast } from '@/composables/useToast'
import { useAuthStore } from '@/stores/auth'
import ProjectMatch from './ProjectMatch.vue'
import { CATEGORIES, searchTemplates } from './templates'

const authStore = useAuthStore()
const library = ref(null)
const loadError = ref('')
const text = ref('')
// 고른 순서대로 둔 키
const picked = ref([])
// 프로젝트를 보고 고른 항목의 이유 { 키: 이유 }
const reasons = ref({})
// 프로젝트에서 쓰는, 환경 변수 이름이 정해진 패키지
const packages = ref([])
const result = ref(null)
const isEnvShown = ref(false)
const isBuilding = ref(false)
const buildError = ref('')
const copyError = ref('')
let latest = 0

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
    library.value = (await listTemplates()).data
  } catch (error) {
    loadError.value = parseApiError(error).message
  }
}

function toggle(key) {
  if (picked.value.includes(key)) picked.value = picked.value.filter((item) => item !== key)
  else if (isFull.value) showToast(`${library.value.max_templates}개까지 고를 수 있습니다.`, { failed: true })
  else picked.value = [...picked.value, key]
}

// Enter를 누르면 가장 잘 맞는 항목을 고른다. 이미 고른 항목은 빼지 않는다.
function pickFirst() {
  const first = found.value[0]?.item.key
  if (!first) return
  if (!picked.value.includes(first)) toggle(first)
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
  packages.value = []
  picked.value = []
}

async function build() {
  const current = ++latest
  buildError.value = ''
  copyError.value = ''
  if (!picked.value.length) {
    result.value = null
    isBuilding.value = false
    return
  }
  isBuilding.value = true
  try {
    const { data } = await buildGitignore(picked.value, packages.value)
    if (current === latest) result.value = data
  } catch (error) {
    if (current !== latest) return
    // 고른 항목과 다른 내용을 복사하지 않게 지운다.
    result.value = null
    const parsed = parseApiError(error)
    buildError.value = parsed.fields.templates?.join(' ') || parsed.message
  } finally {
    if (current === latest) isBuilding.value = false
  }
}

async function copy() {
  copyError.value = ''
  try {
    await navigator.clipboard.writeText(shown.value.content)
    showToast('복사했습니다.')
  } catch {
    copyError.value = '복사하지 못했습니다. 내용을 직접 선택해서 복사하세요.'
  }
}

// 따로 내려받으면 브라우저가 이름 앞의 점을 빼므로 zip 하나로 받는다.
const { isPending: isSaving, message: saveError, submit: save } = useSubmit(async () => {
  saveFile((await downloadGitignore(picked.value, packages.value)).data, 'gitignore.zip', 'application/zip')
})

watch(picked, build)
onMounted(load)
</script>

<template>
  <section class="stack">
    <h1 class="h1">.gitignore 만들기</h1>
    <p class="muted">쓰는 운영체제, 언어, 도구를 고르면 Git에 올리지 않을 파일 목록을 만들어 드립니다.</p>

    <AppSkeleton v-if="!library && !loadError" kind="rows" />
    <div v-else-if="loadError" class="state state--error stack" role="alert">
      <p>{{ loadError }}</p>
      <button class="btn" type="button" @click="load">다시 시도</button>
    </div>
    <div v-else class="maker">
      <div class="choose stack">
        <ProjectMatch v-if="authStore.isAuthenticated" @suggest="applySuggestion" />
        <form class="field" role="search" @submit.prevent="pickFirst">
          <label for="gitignore-search">직접 찾기</label>
          <input
            id="gitignore-search"
            v-model="text"
            class="input"
            type="search"
            maxlength="50"
            autocomplete="off"
            autocapitalize="none"
            spellcheck="false"
            placeholder="예: React, 파이참, Unity"
          />
        </form>

        <div v-if="text.trim()" class="stack">
          <p class="small muted" role="status">
            {{ found.length ? `찾은 항목 ${found.length}개` : `'${text.trim()}'에 맞는 항목이 없습니다. 영어 이름이나 언어 이름으로 찾아보세요.` }}
          </p>
          <div class="chips">
            <button
              v-for="{ item, alias } in found"
              :key="item.key"
              class="chip"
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
            <div class="chips">
              <button
                v-for="item in group.items"
                :key="item.key"
                class="chip"
                type="button"
                :aria-pressed="picked.includes(item.key)"
                @click="toggle(item.key)"
              >
                {{ item.name }}
              </button>
            </div>
          </div>
          <p class="small muted">자주 쓰는 항목입니다. 검색하면 {{ templates.length }}개 중에서 찾습니다.</p>
        </template>
      </div>

      <div class="result stack">
        <div class="page-head">
          <h2 class="h2">고른 항목 {{ picked.length }}개</h2>
          <button v-if="picked.length" class="btn btn--small" type="button" @click="clear">모두 빼기</button>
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
              <button class="btn btn--main" type="button" :disabled="isBuilding || isSaving" @click="save">
                <AppIcon name="download" />두 파일 저장
              </button>
              <button class="btn" type="button" :disabled="isBuilding" @click="copy"><AppIcon name="copy" />보이는 내용 복사</button>
            </div>
            <ErrorText v-if="saveError || copyError">{{ saveError || copyError }}</ErrorText>
            <div class="chips" role="group" aria-label="미리 볼 파일">
              <button
                v-for="(file, index) in files"
                :key="file.filename"
                class="chip"
                type="button"
                :aria-pressed="isEnvShown === (index === 1)"
                @click="isEnvShown = index === 1"
              >
                {{ file.filename }}
              </button>
            </div>
            <pre class="content" tabindex="0" :aria-label="`${shown.filename} 미리보기`" :aria-busy="isBuilding">{{ shown.content }}</pre>
          </template>
          <p v-else-if="isBuilding" class="muted" role="status">만드는 중</p>
        </template>
        <div>
          <details class="more small">
            <summary>어디에 저장하나요?</summary>
            <p class="lines muted">
              <span>gitignore.zip의 압축을 풀고 두 파일을 프로젝트 맨 위 폴더에 넣으세요. </span>
              <span>이미 .gitignore가 있으면 덮어쓰지 말고 필요한 내용을 합치세요. </span>
              <span>이름이 점으로 시작하는 파일은 Mac에서 숨겨지니 Command+Shift+.을 눌러 확인하세요. </span>
            </p>
          </details>
          <details class="more small">
            <summary>이미 Git에 올린 파일도 빠지나요?</summary>
            <p class="lines muted">
              <span>아니요. 아래 명령을 실행하고 커밋해야 다음부터 빠집니다. 내 컴퓨터의 파일은 지워지지 않습니다. </span>
              <span><code>git rm --cached .env</code></span>
              <span>이전 커밋에는 그대로 남으므로, 올린 적이 있는 키나 비밀번호는 새로 발급받으세요. </span>
            </p>
          </details>
          <details class="more small">
            <summary>.env는 어떻게 되나요?</summary>
            <p class="lines muted">
              <span>무엇을 고르든 .env와 개인 키 파일은 항상 올리지 않게 합니다. </span>
              <span>.env.example에는 필요한 이름만 있고 값은 비어 있어 팀원과 함께 볼 수 있습니다. </span>
              <span>복사해서 .env를 만들고 실제 값은 .env에만 적으세요. </span>
            </p>
          </details>
        </div>
        <p class="small muted">
          템플릿 출처: <ExternalLink :href="library.source.source">github/gitignore</ExternalLink> ({{ library.source.license }})
        </p>
      </div>
    </div>
  </section>
</template>

<style scoped>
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

.content {
  max-height: 420px;
  margin: 0;
  padding: 16px;
  overflow: auto;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--brand-tint);
  font-size: var(--fs-small);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

@media (min-width: 1012px) {
  .maker {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 56px;
  }
}
</style>
