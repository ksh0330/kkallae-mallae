<script setup>
import { computed, onMounted, ref } from 'vue'
import { getBaseline } from '@/api/projects'
import AiExplanation from '@/components/AiExplanation.vue'
import AppIcon from '@/components/AppIcon.vue'
import ErrorText from '@/components/ErrorText.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import { useSubmit } from '@/composables/useSubmit'
import StatusTag from '@/views/packages/StatusTag.vue'
import { plainSummary } from '@/views/packages/plainNames'
import { formatDateTime } from '../format'
import { packageKey, packagesInBaseline } from '../pickedPackages'
import { platformLabels } from '../platforms'
import EvidenceIds from './EvidenceIds.vue'
import RequestDecision from './RequestDecision.vue'
import StatusBadge from './StatusBadge.vue'
import { ENVIRONMENT_LABELS, ENVIRONMENT_TONES, findVerdict } from './verdicts'

const props = defineProps({
  request: { type: Object, required: true },
  project: { type: Object, required: true },
  decide: { type: Function, required: true },
  reevaluate: { type: Function, required: true },
})
const emit = defineEmits(['close', 'request'])

const heading = ref(null)
const verdict = computed(() => findVerdict(props.request.verdict))
const detail = computed(() => props.request.verdict_detail ?? {})
const alternatives = computed(() => (detail.value.alternatives ?? []).map((item) => item.package))

// 판정은 요청할 때의 파일과 팀 환경으로 계산한 것이다. 그 뒤에 바뀌었으면 다시 판정할 수 있다.
const existing = computed(() => props.request.already_in_file)
const { isPending, message, submit } = useSubmit(() => props.reevaluate(props.request.id))

// 이미 쓰는 패키지를 새로 추가하라고 하지 않는다. 파일을 읽지 못했으면 표시하지 않는다.
const used = ref([])
// 이미 쓰는 패키지의 버전을 바꾸는 요청이면 다른 패키지를 권하는 목록은 접어 둔다.
const isUpgrade = computed(() => used.value.includes(packageKey(props.request.requirement)))
async function loadUsed() {
  if (!alternatives.value.length || !props.project.latest_dependency_file) return
  try {
    used.value = packagesInBaseline((await getBaseline(props.project.id, 'agents')).data.content)
  } catch {
    // 표시가 없어도 후보는 볼 수 있다.
  }
}

onMounted(() => {
  heading.value.focus()
  loadUsed()
})
</script>

<template>
  <article class="stack request-detail" aria-labelledby="request-heading">
    <div class="head">
      <h3 id="request-heading" ref="heading" class="h2" tabindex="-1">{{ request.requirement }}</h3>
      <button class="btn btn--icon btn--text" type="button" aria-label="요청 상세 닫기" title="닫기" @click="emit('close')">
        <AppIcon name="close" />
      </button>
    </div>

    <div class="split">
      <div class="stack">
        <div class="verdict" :class="`v-${verdict.value}`">
          <p class="verdict__word">{{ verdict.label }}</p>
          <p class="verdict__why"><SentenceLines :text="verdict.summary" /></p>
        </div>

        <template v-if="detail.reasons?.length">
          <h4 class="sub">이유</h4>
          <ul>
            <li v-for="(reason, index) in detail.reasons" :key="index" class="reason">
              <strong>{{ reason.package }}</strong>
              <span>{{ reason.message }}</span>
              <EvidenceIds v-if="reason.evidence_ids?.length" :ids="reason.evidence_ids" />
            </li>
          </ul>
        </template>

        <component :is="isUpgrade ? 'details' : 'div'" v-if="alternatives.length" :class="isUpgrade ? 'more' : 'stack'">
          <summary v-if="isUpgrade">대신 쓸 만한 후보 {{ alternatives.length }}개</summary>
          <h4 v-else class="sub">대신 쓸 만한 후보</h4>
          <ul class="alternatives">
            <li v-for="name in alternatives" :key="name" class="alternative">
              <span>
                <RouterLink :to="{ name: 'package-detail', params: { name } }">{{ name }}</RouterLink>
                <span v-if="plainSummary(name)" class="small muted plain">{{ plainSummary(name) }}</span>
              </span>
              <span v-if="used.includes(name)" class="info-tag"><AppIcon name="check" :size="16" />이미 쓰고 있음</span>
              <button v-else class="btn btn--small" type="button" :disabled="request.requirement === name" @click="emit('request', name)">
                {{ name }} 요청하기
              </button>
            </li>
          </ul>
        </component>
      </div>

      <div class="side stack decision">
        <dl class="facts">
          <dt>요청 이유</dt>
          <dd class="purpose">{{ request.purpose }}</dd>
          <dt>요청자</dt>
          <dd>{{ request.requester?.username ?? '탈퇴한 사용자' }}</dd>
          <template v-if="request.status !== 'pending'">
            <dt>상태</dt>
            <dd class="environment">
              <StatusBadge :status="request.status" />
              <template v-if="request.decided_at"> {{ request.decided_by?.username ?? '탈퇴한 사용자' }}</template>
            </dd>
          </template>
          <template v-if="request.decision_note">
            <dt>결정 메모</dt>
            <dd class="purpose">{{ request.decision_note }}</dd>
          </template>
        </dl>
        <p v-if="existing" class="small">
          <strong>이미 있음</strong> {{ existing.line_number }}번째 줄 <code>{{ existing.requirement }}</code><br />
          {{ existing.is_same ? '승인해도 파일이 바뀌지 않아요.' : '승인하면 이 줄이 바뀌어요.' }}
        </p>
        <div v-if="request.is_outdated" class="stack outdated">
          <p class="small">판정한 뒤에 의존성 파일이나 팀 환경이 바뀌었어요.</p>
          <button class="btn" type="button" :disabled="isPending" @click="submit()">
            <span v-if="isPending" class="spinner" aria-hidden="true" /><AppIcon v-else name="refresh" />{{ isPending ? '판정하는 중' : '다시 판정' }}
          </button>
          <ErrorText v-if="message">{{ message }}</ErrorText>
        </div>
        <RequestDecision v-if="request.status === 'pending'" :request="request" :decide="decide" />
      </div>
    </div>

    <AiExplanation target="package_request" :target-id="request.id" />

    <details v-if="detail.existing_reasons?.length" class="more">
      <summary>요청 전부터 있던 취약점: 패키지 {{ detail.existing_reasons.length }}개</summary>
      <p class="small muted">이미 쓰는 패키지의 문제라서 이번 판정에서는 뺐습니다.</p>
      <ul>
        <li v-for="reason in detail.existing_reasons" :key="reason.package" class="reason">
          <strong>{{ reason.package }}</strong>
          <EvidenceIds v-if="reason.evidence_ids?.length" :ids="reason.evidence_ids" />
        </li>
      </ul>
    </details>
    <details class="more">
      <summary>팀 환경별 결과와 판정 기록</summary>
      <ul>
        <li v-for="(environment, index) in detail.environments ?? []" :key="index" class="environment">
          <span>
            {{ platformLabels([environment.platform]) || environment.platform }} · Python
            {{ environment.python_version }}
          </span>
          <StatusTag :tone="ENVIRONMENT_TONES[environment.status] ?? ENVIRONMENT_TONES.unknown">
            {{ ENVIRONMENT_LABELS[environment.status] ?? ENVIRONMENT_LABELS.unknown }}
          </StatusTag>
        </li>
      </ul>
      <dl class="facts">
        <dt>입력</dt>
        <dd>{{ request.raw_text }}</dd>
        <template v-if="detail.resolved_version">
          <dt>확인한 버전</dt>
          <dd>{{ detail.resolved_version }}</dd>
        </template>
        <dt>요청 시각</dt>
        <dd>{{ formatDateTime(request.created_at) }}</dd>
        <template v-if="request.decided_at">
          <dt>결정 시각</dt>
          <dd>{{ formatDateTime(request.decided_at) }}</dd>
        </template>
      </dl>
    </details>
  </article>
</template>

<style scoped>
.head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.request-detail {
  overflow-wrap: anywhere;
}

.sub {
  margin: 8px 0 0;
}

.purpose {
  white-space: pre-line;
}

.environment {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 12px;
  padding-block: 6px;
}

.alternatives {
  display: grid;
  gap: 4px;
}

.alternative {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px 16px;
}

.alternative .info-tag,
.alternative .btn {
  flex: none;
}

.plain {
  display: block;
}

.outdated {
  gap: 8px;
  justify-items: start;
}

/* 옆에 놓일 때도 상자의 위쪽 테두리를 남긴다. */
.split > .decision {
  border-top: 1px solid var(--line);
}

.decision {
  padding: 20px;
  border: 1px solid var(--line);
  border-radius: 12px;
}

@media (min-width: 1012px) {
  .decision .facts {
    grid-template-columns: 5em minmax(0, 1fr);
  }
}
</style>
