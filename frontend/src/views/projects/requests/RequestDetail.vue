<script setup>
import { computed, onMounted, ref } from 'vue'
import AiExplanation from '@/components/AiExplanation.vue'
import AppIcon from '@/components/AppIcon.vue'
import SentenceLines from '@/components/SentenceLines.vue'
import StatusTag from '@/views/packages/StatusTag.vue'
import { plainSummary } from '@/views/packages/plainNames'
import { formatDateTime } from '../format'
import { platformLabels } from '../platforms'
import EvidenceIds from './EvidenceIds.vue'
import RequestDecision from './RequestDecision.vue'
import VerdictLabel from './VerdictLabel.vue'
import { ENVIRONMENT_LABELS, ENVIRONMENT_TONES, findVerdict, STATUS_ICONS, STATUS_LABELS, VERDICTS } from './verdicts'

const props = defineProps({
  request: { type: Object, required: true },
  project: { type: Object, required: true },
  decide: { type: Function, required: true },
})
const emit = defineEmits(['close'])

const heading = ref(null)
const verdict = computed(() => findVerdict(props.request.verdict))
const detail = computed(() => props.request.verdict_detail ?? {})
const alternatives = computed(() => (detail.value.alternatives ?? []).map((item) => item.package))

// 판정은 요청할 때의 파일과 팀 환경으로 계산한 것이다. 그 뒤에 바뀌었으면 결정하기 전에 알린다.
const isOutdated = computed(() => {
  const { latest_dependency_file: file, python_version: python, platforms } = props.project
  const judged = (detail.value.environments ?? []).map((item) => `${item.python_version} ${item.platform}`)
  const current = platforms.map((platform) => `${python} ${platform}`)
  return (
    (file && new Date(file.created_at) > new Date(props.request.created_at)) ||
    judged.sort().join() !== current.sort().join()
  )
})

onMounted(() => heading.value.focus())
</script>

<template>
  <article class="stack request-detail" aria-labelledby="request-heading">
    <div class="head">
      <h3 id="request-heading" ref="heading" class="h2" tabindex="-1">{{ request.requirement }}</h3>
      <button class="btn btn--icon" type="button" aria-label="요청 상세 닫기" title="닫기" @click="emit('close')">
        <AppIcon name="close" />
      </button>
    </div>

    <div class="verdict" :class="`v-${verdict.value}`">
      <p class="verdict__word">{{ verdict.label }}</p>
      <p class="verdict__why"><SentenceLines :text="verdict.summary" /></p>
      <ul class="scale" aria-label="판정 단계">
        <li
          v-for="step in VERDICTS"
          :key="step.value"
          :aria-current="step.value === verdict.value ? 'true' : undefined"
        >
          <VerdictLabel :value="step.value" />
        </li>
      </ul>
    </div>

    <template v-if="detail.reasons?.length">
      <h4 class="sub">이유</h4>
      <ul>
        <li v-for="(reason, index) in detail.reasons" :key="index" class="reason">
          <strong>{{ reason.package }}</strong>
          <span v-if="plainSummary(reason.package)" class="small muted">{{ plainSummary(reason.package) }}</span>
          <span>{{ reason.message }}</span>
          <EvidenceIds v-if="reason.evidence_ids?.length" :ids="reason.evidence_ids" />
        </li>
      </ul>
    </template>

    <template v-if="detail.existing_reasons?.length">
      <h4 class="sub">요청 전부터 있던 취약점</h4>
      <p class="lines small muted">
        <span>이미 쓰는 패키지의 문제라서 이번 판정에서는 뺐습니다. </span>
        <span>취약점 분석을 실행해 바꿀 버전을 확인하세요. </span>
      </p>
      <ul>
        <li v-for="reason in detail.existing_reasons" :key="reason.package" class="reason">
          <strong>{{ reason.package }}</strong>
          <span v-if="plainSummary(reason.package)" class="small muted">{{ plainSummary(reason.package) }}</span>
          <EvidenceIds v-if="reason.evidence_ids?.length" :ids="reason.evidence_ids" />
        </li>
      </ul>
    </template>

    <template v-if="detail.environments?.length">
      <h4 class="sub">팀 환경에서 같이 설치되는지</h4>
      <ul>
        <li v-for="(environment, index) in detail.environments" :key="index" class="environment">
          <span>
            {{ platformLabels([environment.platform]) || environment.platform }} · Python
            {{ environment.python_version }}
          </span>
          <StatusTag :tone="ENVIRONMENT_TONES[environment.status] ?? ENVIRONMENT_TONES.unknown">
            {{ ENVIRONMENT_LABELS[environment.status] ?? ENVIRONMENT_LABELS.unknown }}
          </StatusTag>
        </li>
      </ul>
    </template>

    <template v-if="alternatives.length">
      <h4 class="sub">대신 쓸 만한 후보</h4>
      <ul class="alternatives">
        <li v-for="name in alternatives" :key="name">
          <RouterLink :to="{ name: 'package-detail', params: { name } }">{{ name }}</RouterLink>
          <p v-if="plainSummary(name)" class="small muted">{{ plainSummary(name) }}</p>
        </li>
      </ul>
      <p class="lines small muted">
        <span>용도가 비슷한 패키지입니다. </span>
        <span>쓰려면 추가 요청을 따로 올려 판정을 받으세요. </span>
      </p>
    </template>

    <AiExplanation target="package_request" :target-id="request.id" />

    <h4 class="sub">요청 내용</h4>
    <dl class="facts">
      <dt>이유</dt>
      <dd class="purpose">{{ request.purpose }}</dd>
      <dt>요청자</dt>
      <dd>{{ request.requester?.username ?? '탈퇴한 사용자' }} · {{ formatDateTime(request.created_at) }}</dd>
      <dt>상태</dt>
      <dd>
        <span class="info-tag">
          <AppIcon :name="STATUS_ICONS[request.status]" :size="16" />{{ STATUS_LABELS[request.status] }}
        </span>
        <template v-if="request.decided_at">
          · {{ request.decided_by?.username ?? '탈퇴한 사용자' }} · {{ formatDateTime(request.decided_at) }}
        </template>
      </dd>
      <template v-if="request.decision_note">
        <dt>결정 메모</dt>
        <dd class="purpose">{{ request.decision_note }}</dd>
      </template>
    </dl>
    <details class="more">
      <summary>입력한 내용과 판정 기록</summary>
      <dl class="facts">
        <dt>입력</dt>
        <dd>{{ request.raw_text }}</dd>
        <template v-if="detail.resolved_version">
          <dt>확인한 버전</dt>
          <dd>{{ detail.resolved_version }}</dd>
        </template>
        <template v-if="detail.checked_at">
          <dt>판정 시각</dt>
          <dd>{{ formatDateTime(detail.checked_at) }}</dd>
        </template>
      </dl>
    </details>

    <p v-if="request.status === 'pending' && isOutdated" class="lines panel">
      <span>판정한 뒤에 의존성 파일이나 팀 환경이 바뀌었습니다. </span>
      <span>승인하기 전에 같은 패키지를 다시 요청해 최신 판정을 확인하세요. </span>
    </p>
    <RequestDecision
      v-if="request.status === 'pending'"
      :request="request"
      :decide="decide"
    />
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
</style>
