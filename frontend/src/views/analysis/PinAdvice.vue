<script setup>
import { computed, nextTick, ref } from 'vue'
import { refreshAiUsage } from '@/api/ai'
import { recommendPins } from '@/api/projects'
import { isTimeout, parseApiError } from '@/api/errors'
import AppIcon from '@/components/AppIcon.vue'
import CodeBlock from '@/components/CodeBlock.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import TaskProgress from '@/components/TaskProgress.vue'
import { saveFile } from '@/composables/saveFile'
import { useKept } from '@/composables/useKept'
import { showToast } from '@/composables/useToast'
import StatusTag from '@/views/packages/StatusTag.vue'
import AiUse from './AiUse.vue'
import ApplyChanges from './ApplyChanges.vue'
import { PLAN_STATUS, PLATFORM, SECURITY_STATUS, unpinnedLines } from './labels'

// 버전을 고정하지 않은 패키지에 고정할 버전을 추천한다. 후보와 검사는 서버가 하고 AI는 후보 중에서 고른다.
// 이 분석에 쓴 파일을 기준으로 하므로 예전 분석을 보고 있어도 화면의 결과와 어긋나지 않는다.
const props = defineProps({
  run: { type: Object, required: true },
})

const STEPS = [
  '같이 설치되는 버전 후보 찾기',
  '후보마다 알려진 취약점(OSV) 확인하기',
  'AI가 후보 중에서 고르고 이유 쓰기',
]

const count = computed(() => unpinnedLines(props.run).length)
const pending = ref(false)
const failure = ref(null)
const result = useKept(`pins:${props.run.id}`, null)
const title = ref(null)

const picked = computed(() => result.value.recommendations.filter((item) => item.version))
const skipped = computed(() => result.value.recommendations.filter((item) => !item.version))
const remaining = computed(() =>
  result.value.combination.remaining
    .filter((entry) => entry.judgement === 'affected')
    .reduce((total, entry) => total + entry.evidence_ids.length, 0),
)
// 다시 눌러도 같은 답이 오는 경우에는 다시 시도 버튼을 보이지 않는다.
const NO_RETRY = ['AI_DISABLED', 'AI_LIMIT_EXCEEDED', 'NO_CANDIDATES']
// 추천을 적용하면 설치되는 패키지. 환경마다 버전이 달라도 패키지 하나로 센다.
const checked = computed(() => {
  const packages = result.value.combination.packages ?? []
  const count = (list) => new Set(list.map((item) => item.package)).size
  const all = count(packages)
  const direct = count(packages.filter((item) => item.direct))
  return { all, direct, brought: all - direct, unknown: count(packages.filter((item) => item.security_status === 'unknown')) }
})
const canRetryAi = computed(() => !result.value.ai.used && !NO_RETRY.includes(result.value.ai.code))
const aiMessage = computed(() =>
  result.value.ai.code === 'AI_DISABLED' ? 'AI를 쓸 수 없어 규칙으로 고른 버전을 보여줍니다.' : result.value.ai.message,
)

function describe(error) {
  if (isTimeout(error)) return { text: '2분 안에 추천을 받지 못했습니다. 잠시 후 다시 시도하세요.', retry: true }
  const { status, message, fields } = parseApiError(error)
  if (status === 403 || status === 404) return { text: '이 프로젝트의 팀원만 추천을 받을 수 있습니다.', retry: false }
  if (status === 400) return { text: fields.dependency_file?.join(' ') || message, retry: false }
  return { text: message, retry: true }
}

async function ask() {
  if (pending.value) return
  pending.value = true
  failure.value = null
  result.value = null
  try {
    result.value = (await recommendPins(props.run.project.id, props.run.dependency_file)).data
  } catch (error) {
    failure.value = describe(error)
  } finally {
    pending.value = false
    refreshAiUsage()
  }
  if (!result.value) return
  // 긴 결과가 한 화면에 들어오도록 제목을 맨 위로 올린다.
  await nextTick()
  title.value?.focus({ preventScroll: true })
  title.value?.scrollIntoView()
}

// 추천한 버전을 서버가 취약점 목록과 비교한 결과
function check(item) {
  const found = item.candidates.find((candidate) => candidate.version === item.version)
  if (!found) return null
  const { tone, text } = SECURITY_STATUS[found.security_status] ?? SECURITY_STATUS.unknown
  return { tone, text: found.evidence_ids.length ? `취약점 기록 ${found.evidence_ids.length}건` : text }
}

const environments = (item) =>
  item.environment_versions
    .filter(({ version }) => version)
    .map(({ platform, python_version: python, version }) => `${PLATFORM[platform] || platform}, Python ${python}: ${version}`)

// 모든 후보에 같은 취약점 기록이 있으면 버전을 바꿔서 없앨 수 없다.
function hasNoFix(item) {
  const [first, ...rest] = item.candidates.map((candidate) => candidate.evidence_ids)
  return Boolean(first) && first.some((id) => rest.every((ids) => ids.includes(id)))
}
const applyLabel = computed(() => (picked.value.every(hasNoFix) ? '현재 버전으로 고정' : '이 버전 적용'))

// 서버가 만든 파일을 그대로 저장한다. 확인 창에는 바뀌는 줄만 보여준다.
async function pinnedFile() {
  const content = result.value.requirements_txt
  const after = content.split(/\r\n|\r|\n/)
  return {
    content,
    lines: picked.value.map(({ line_number: number }) => ({
      before: props.run.items.find((item) => item.line_number === number)?.raw_line.trim() ?? '',
      after: after[number - 1]?.trim() ?? '',
    })),
  }
}

function download() {
  saveFile(result.value.requirements_txt, 'requirements.txt')
  showToast('requirements.txt를 내려받았습니다.')
}
</script>

<template>
  <section v-if="count" class="section stack" aria-labelledby="pin-title">
    <h3 id="pin-title" ref="title" class="h2" tabindex="-1">고정할 버전 추천</h3>
    <template v-if="!result">
      <p class="lines">
        <span>버전을 고정하지 않은 패키지가 {{ count }}개 있습니다. </span>
        <span>설치하는 날에 따라 다른 버전이 깔릴 수 있습니다. </span>
      </p>
      <p>
        <button class="btn" type="button" :disabled="pending" @click="ask">
          <span v-if="pending" class="spinner" aria-hidden="true" /><AppIcon v-else name="spark" />{{ pending ? '추천을 받는 중' : 'AI에게 버전 추천받기' }}<AiUse v-if="!pending" />
        </button>
      </p>
      <TaskProgress
        :pending="pending"
        title="고정할 버전을 찾는 중"
        :steps="STEPS"
        :error="failure?.text"
        :retryable="failure?.retry"
        @retry="ask"
      />
    </template>

    <template v-else>
      <div v-if="aiMessage" class="panel notice">
        <p><SentenceLines :text="aiMessage" /></p>
        <button v-if="canRetryAi" class="btn" type="button" @click="ask"><AppIcon name="refresh" />다시 시도</button>
      </div>
      <div class="split">
        <div class="stack">
          <ul>
            <li v-for="item in picked" :key="item.line_number" class="reason pin">
              <p class="pin__move">
                <span class="pin__name">{{ item.package }}</span>
                <span class="muted">고정 안 됨<template v-if="item.specifier"> ({{ item.specifier }})</template></span>
                <span aria-hidden="true">→</span>
                <span class="sr-only">추천 버전</span>
                <strong>{{ item.version }}</strong>
                <StatusTag v-if="check(item)" :tone="check(item).tone">{{ check(item).text }}</StatusTag>
              </p>
              <p v-if="hasNoFix(item)" class="nofix"><strong>고친 버전이 아직 없어요.</strong></p>
              <p><span class="info-tag">{{ item.source === 'ai' ? 'AI가 고름' : '규칙으로 고름' }}</span></p>
              <p class="why"><SentenceLines :text="item.reason" /></p>
            </li>
            <li v-for="item in skipped" :key="item.line_number" class="reason pin">
              <p class="pin__move">
                <span class="pin__name">{{ item.package }}</span>
                <span class="muted">고정하지 못함</span>
              </p>
              <p><SentenceLines :text="item.reason" /></p>
              <p v-if="environments(item).length" class="small muted">{{ environments(item).join(' / ') }}</p>
            </li>
          </ul>
        </div>

        <div class="side stack">
          <div v-if="picked.length" class="panel stack">
            <h3>서버가 검사한 결과</h3>
            <p>
              <StatusTag :tone="(PLAN_STATUS[result.combination.status] ?? PLAN_STATUS.unknown).tone">
                {{ (PLAN_STATUS[result.combination.status] ?? PLAN_STATUS.unknown).text }}
              </StatusTag>
            </p>
            <div v-if="checked.all">
              <p class="checked">확인한 패키지 <strong>{{ checked.all }}개</strong></p>
              <p class="small muted">파일에 적은 {{ checked.direct }}개, 딸려 오는 {{ checked.brought }}개</p>
              <p v-if="checked.unknown" class="small">그중 {{ checked.unknown }}개는 취약점을 확인하지 못했습니다.</p>
            </div>
            <p v-if="remaining">함께 설치되는 패키지까지 취약점 기록 {{ remaining }}건이 남습니다.</p>
            <p class="lines small muted">
              <span>찾지 못했다고 해서 안전하다는 뜻은 아닙니다. </span>
              <span>코드가 그대로 동작하는지는 테스트로 확인하세요. </span>
            </p>
          </div>
          <h3>버전을 고정한 requirements.txt</h3>
          <template v-if="picked.length && result.requirements_txt">
            <p v-if="skipped.length" class="small">{{ skipped.length }}개는 고정하지 못해 원래 내용 그대로입니다.</p>
            <CodeBlock :code="result.requirements_txt" filename="requirements.txt" />
            <div class="actions">
              <ApplyChanges :run="run" :label="applyLabel" :prepare="pinnedFile" />
              <button class="btn" type="button" @click="download"><AppIcon name="download" />내려받기</button>
            </div>
          </template>
          <p v-else class="muted">고정한 버전이 없어 바뀐 파일이 없습니다.</p>
        </div>
      </div>
    </template>
  </section>
</template>

<style scoped>
#pin-title {
  scroll-margin-top: calc(var(--topbar) + 16px);
  outline: 0;
}

h3 {
  margin: 0;
}

.notice {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.why {
  max-width: 40em;
}

.nofix {
  color: var(--block);
}

.checked strong {
  font-size: var(--fs-h2);
  font-weight: 800;
}

.pin__name {
  min-width: 6em;
  font-size: var(--fs-lead);
  font-weight: 700;
}

.pin__move {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 12px;
}

.pin__move strong {
  font-size: var(--fs-h2);
  font-weight: 800;
}
</style>
