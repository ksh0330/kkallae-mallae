<script setup>
import { computed, nextTick, ref } from 'vue'
import { refreshAiUsage } from '@/api/ai'
import { recommendPins } from '@/api/projects'
import { isTimeout, parseApiError } from '@/api/errors'
import AppIcon from '@/components/AppIcon.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import TaskProgress from '@/components/TaskProgress.vue'
import { saveFile } from '@/composables/saveFile'
import { useKept } from '@/composables/useKept'
import { showToast } from '@/composables/useToast'
import StatusTag from '@/views/packages/StatusTag.vue'
import AiUse from './AiUse.vue'
import ApplyChanges from './ApplyChanges.vue'
import { checkLatest } from './applyChanges'
import { PLAN_STATUS, PLATFORM, SECURITY_STATUS, countAdvisories, unpinnedLines } from './labels'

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
    .reduce((total, entry) => total + countAdvisories(null, entry.evidence_ids), 0),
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
  return { tone, text: found.evidence_ids.length ? `취약점 ${countAdvisories(null, found.evidence_ids)}개` : text }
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
// 끈 패키지의 줄 번호. 처음에는 모두 켜져 있다.
const off = ref(new Set())
const chosen = computed(() => picked.value.filter((item) => !off.value.has(item.line_number)))
function toggle(number) {
  const next = new Set(off.value)
  if (!next.delete(number)) next.add(number)
  off.value = next
}
const applyLabel = computed(() =>
  chosen.value.length && chosen.value.every(hasNoFix) ? '현재 버전으로 고정' : `고른 ${chosen.value.length}개 적용`,
)
const showPlans = () => document.getElementById('plans')?.scrollIntoView()
const written = (item) =>
  props.run.items.find((row) => row.line_number === item.line_number)?.raw_line.trim() ?? item.package

// 지금 파일에서 고른 줄만 서버가 만든 줄로 바꾼다. 확인 창에는 바뀌는 줄만 보여준다.
async function pinnedFile() {
  const latest = await checkLatest(props.run)
  const NEWLINE = /(\r\n|\r|\n)/
  const parts = latest.requirements_txt.split(NEWLINE)
  const suggested = result.value.requirements_txt.split(NEWLINE)
  const lines = chosen.value.map(({ line_number: number }) => {
    const index = (number - 1) * 2
    const before = parts[index]?.trim() ?? ''
    parts[index] = suggested[index]
    return { before, after: suggested[index]?.trim() ?? '' }
  })
  return { content: parts.join(''), lines }
}

async function download() {
  try {
    saveFile((await pinnedFile()).content, 'requirements.txt')
    showToast('requirements.txt를 내려받았어요.')
  } catch (error) {
    showToast(error.message || '파일을 만들지 못했어요.', { failed: true })
  }
}
</script>

<template>
  <section v-if="count" class="section stack" aria-labelledby="pin-title">
    <h2 id="pin-title" ref="title" class="h2" tabindex="-1">AI로 버전 정하기</h2>
    <template v-if="!result">
      <p class="lines">
        <span>버전이 없거나 범위로 적힌 패키지가 {{ count }}개 있어요. </span>
        <span>AI가 버전을 정하면 골라서 적용할 수 있어요. </span>
      </p>
      <p>
        <button class="btn" type="button" :disabled="pending" @click="ask">
          <span v-if="pending" class="spinner" aria-hidden="true" /><AppIcon v-else name="spark" />{{ pending ? '추천을 받는 중' : 'AI에게 버전 정해 달라고 하기' }}<AiUse v-if="!pending" />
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
      <table class="table table--cards pins">
        <thead>
          <tr>
            <th scope="col">패키지</th><th scope="col">현재</th><th scope="col">AI 선택</th>
            <th scope="col" class="col-vuln">취약점</th><th scope="col" class="why">이유</th><th scope="col" class="col-use">사용</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in picked" :key="item.line_number" :class="{ off: off.has(item.line_number) }">
            <td data-label="패키지"><strong>{{ item.package }}</strong></td>
            <td data-label="현재"><code class="muted">{{ written(item) }}</code></td>
            <td data-label="AI 선택">
              <span><strong>{{ item.version }}</strong><span v-if="item.source !== 'ai'" class="small muted block">규칙으로 고름</span></span>
            </td>
            <td data-label="취약점"><span><StatusTag v-if="check(item)" :tone="check(item).tone">{{ check(item).text }}</StatusTag></span></td>
            <td data-label="이유">
              <span><strong v-if="hasNoFix(item)" class="nofix block">{{ item.specifier ? '범위 안에 고친 버전 없음' : '고친 버전 없음' }}</strong>{{ item.reason }}</span>
            </td>
            <td data-label="사용">
              <button
                class="switch"
                type="button"
                role="switch"
                :aria-checked="!off.has(item.line_number)"
                :aria-label="`${item.package} 사용`"
                @click="toggle(item.line_number)"
              ><span /></button>
            </td>
          </tr>
          <tr v-for="item in skipped" :key="item.line_number">
            <td data-label="패키지"><strong>{{ item.package }}</strong></td>
            <td data-label="현재"><code class="muted">{{ written(item) }}</code></td>
            <td data-label="AI 선택" class="muted">정하지 못함</td>
            <td data-label="취약점">-</td>
            <td data-label="이유">
              <span>{{ item.reason }}<span v-if="environments(item).length" class="small muted block">{{ environments(item).join(' / ') }}</span></span>
            </td>
            <td data-label="사용">-</td>
          </tr>
        </tbody>
      </table>

      <template v-if="picked.length && result.requirements_txt">
        <p class="pin__summary">
          <StatusTag :tone="(PLAN_STATUS[result.combination.status] ?? PLAN_STATUS.unknown).tone">
            {{ (PLAN_STATUS[result.combination.status] ?? PLAN_STATUS.unknown).text }}
          </StatusTag>
          <span v-if="checked.all" class="small">딸려 오는 것까지 {{ checked.all }}개 확인</span>
          <span v-if="checked.unknown" class="small">· {{ checked.unknown }}개는 미확인</span>
          <span v-if="remaining" class="small">· 프로젝트 전체에 남는 취약점 {{ remaining }}개</span>
          <button v-if="remaining && run.plans.length" class="btn btn--text" type="button" @click="showPlans">
            두 가지 방법 비교<AppIcon name="chevron-right" :size="16" />
          </button>
        </p>
        <p v-if="chosen.length < picked.length" class="small muted">일부만 고르면 조합이 달라질 수 있어요. 적용한 뒤 다시 분석해 확인해요.</p>
        <div class="actions">
          <ApplyChanges v-if="chosen.length" :run="run" :label="applyLabel" :prepare="pinnedFile" main />
          <button class="btn btn--text" type="button" :disabled="!chosen.length" @click="download"><AppIcon name="download" />파일로 받기</button>
        </div>
      </template>
    </template>
  </section>
</template>

<style scoped>
#pin-title {
  scroll-margin-top: calc(var(--topbar) + 16px);
  outline: 0;
}

.notice {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.pin__summary {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 10px;
}

.pins td {
  overflow-wrap: anywhere;
}

.pins .why {
  width: 30%;
}

.col-vuln {
  width: 12em;
}

/* 긴 판정 이름이 옆의 이유 칸을 덮지 않게 줄을 바꾼다. */
.pins :deep(.tag) {
  white-space: normal;
}

.col-use {
  width: 5em;
}

.block {
  display: block;
}

.off strong {
  color: var(--ink-2);
}

.nofix {
  color: var(--block);
}

.switch {
  display: inline-flex;
  align-items: center;
  justify-self: start;
  width: 48px;
  height: 44px;
  padding: 0;
  border: 0;
  background: none;
  cursor: pointer;
}

.switch span {
  position: relative;
  width: 48px;
  height: 26px;
  border-radius: 13px;
  background: var(--line-strong);
}

.switch span::after {
  content: '';
  position: absolute;
  top: 3px;
  left: 3px;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #fff;
  transition: transform 0.15s;
}

.switch[aria-checked='true'] span {
  background: var(--brand);
}

.switch[aria-checked='true'] span::after {
  transform: translateX(22px);
}
</style>
