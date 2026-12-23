<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { refreshAiUsage } from '@/api/ai'
import { getBaseline, recommendReplacement } from '@/api/projects'
import AiExplanation from '@/components/AiExplanation.vue'
import AppDialog from '@/components/AppDialog.vue'
import AiQuota from '@/components/AiQuota.vue'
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
  cancel: { type: Function, required: true },
  // 추천받은 버전으로 새 요청을 올린다.
  useRecommendation: { type: Function, required: true },
})
const emit = defineEmits(['request'])

const confirm = ref(null)
const cancelling = useSubmit(async () => {
  await props.cancel(props.request.id)
})

// 추천은 서버가 실제 버전을 검사해 통과한 것만 돌려준다.
const advice = ref(null)
const asking = useSubmit(async () => {
  // 실패해도 횟수는 줄 수 있으므로 끝나면 남은 횟수를 다시 본다.
  advice.value = (await recommendReplacement(props.project.id, props.request.id).finally(refreshAiUsage)).data
})
const applying = useSubmit(() => props.useRecommendation(props.request, advice.value.recommendation.requirement))
const canRecommend = computed(() =>
  props.request.status === 'rejected' || (props.request.status === 'pending' && props.request.verdict !== 'pass'),
)
const isSelfApproved = computed(() => props.request.status === 'approved'
  && Boolean(props.request.requester) && props.request.requester.id === props.request.decided_by?.id)
const verdict = computed(() => findVerdict(props.request.verdict))
const detail = computed(() => props.request.verdict_detail ?? {})
// 팀 환경 가운데 같이 설치되는 곳의 수
const environments = computed(() => detail.value.environments ?? [])
const installable = computed(() => environments.value.filter(({ status }) => status === 'resolved').length)
const alternatives = computed(() => (detail.value.alternatives ?? []).map((item) => item.package))

// 판정은 요청할 때의 파일과 팀 환경으로 계산한 것이다. 그 뒤에 바뀌었으면 다시 판정할 수 있다.
const existing = computed(() => props.request.already_in_file)
const { isPending, message, submit } = useSubmit(() => props.reevaluate(props.request.id))

// 이미 쓰는 패키지를 새로 추가하라고 하지 않는다. 파일을 읽지 못했으면 표시하지 않는다.
const used = ref([])
// 이미 쓰는 패키지의 버전을 바꾸는 요청이면 다른 패키지를 권하는 목록은 접어 둔다.
const isUpgrade = computed(() => used.value.includes(packageKey(props.request.requirement)))
// 추천이 다른 패키지이면 버전 바꾸기가 아니라고 밝힌다.
const isOther = computed(() => {
  const picked = advice.value?.recommendation?.requirement
  return Boolean(picked) && packageKey(picked) !== packageKey(props.request.requirement)
})
const similar = computed(() => alternatives.value.filter((name) => used.value.includes(packageKey(name))))
async function loadUsed() {
  if ((!alternatives.value.length && !canRecommend.value) || !props.project.latest_dependency_file) return
  try {
    used.value = packagesInBaseline((await getBaseline(props.project.id, 'agents')).data.content)
  } catch {
    // 표시가 없어도 후보는 볼 수 있다.
  }
}

onMounted(loadUsed)
// 펼쳐 둔 채 다른 요청을 승인해 파일이 바뀌면 사용 중인 패키지를 다시 읽는다.
watch(() => props.project.latest_dependency_file?.id, loadUsed)
</script>

<template>
  <article class="stack request-detail" :aria-label="`${request.requirement} 요청`">
    <div class="summary" :class="`v-${verdict.value}`">
      <p class="summary__line">
        <strong class="summary__verdict">{{ verdict.label }}</strong>
        <span class="summary__move">
          <template v-if="existing && !existing.is_same">{{ existing.requirement }} → </template>{{ request.requirement }}
        </span>
      </p>
      <p class="small"><SentenceLines :text="verdict.summary" /></p>
      <p v-if="environments.length" class="install">
        <strong>팀 환경 {{ environments.length }}개 중 {{ installable }}개에서 충돌 없음</strong>
      </p>
    </div>

    <div v-if="canRecommend" class="stack outdated">
      <button v-if="!advice" class="btn" type="button" :disabled="asking.isPending.value" @click="asking.submit()">
        <span v-if="asking.isPending.value" class="spinner" aria-hidden="true" /><AppIcon v-else name="spark" />{{ asking.isPending.value ? '버전을 검사하는 중' : 'AI 추천 버전 확인' }}
      </button>
      <template v-else-if="advice.recommendation">
        <p><strong>{{ advice.recommendation.requirement }}</strong> <span class="tag v-pass">통과</span></p>
        <p v-if="isOther" class="small"><strong>버전 변경이 아닌 다른 패키지로의 교체 추천입니다.</strong></p>
        <p v-if="isOther && similar.length" class="small">같은 용도로 이미 사용 중인 패키지: {{ similar.join(', ') }}. 추가하기 전에 확인하세요.</p>
        <p class="small">{{ advice.recommendation.reason }}</p>
        <button class="btn btn--main" type="button" :disabled="applying.isPending.value" @click="applying.submit()">
          <span v-if="applying.isPending.value" class="spinner" aria-hidden="true" />{{ isOther ? '이 패키지로 요청 올리기' : '이 버전으로 요청 올리기' }}
        </button>
      </template>
      <p v-else class="small">{{ advice.message }}</p>
      <AiQuota :refresh-key="asking.isPending.value" />
      <ErrorText v-if="asking.message.value || applying.message.value">{{ asking.message.value || applying.message.value }}</ErrorText>
    </div>

    <dl class="facts info">
      <dt>요청 시각</dt>
      <dd>{{ formatDateTime(request.created_at) }}</dd>
      <dt>요청 이유</dt>
      <dd class="purpose">{{ request.purpose }}</dd>
      <dt>요청자</dt>
      <dd>{{ request.requester?.username ?? '탈퇴한 사용자' }}</dd>
      <template v-if="existing">
        <dt>지금 파일</dt>
        <dd>
          {{ existing.line_number }}번째 줄 <code>{{ existing.requirement }}</code><br>
          {{ existing.is_same ? '승인해도 변경되지 않습니다' : '승인하면 변경됩니다' }}
        </dd>
      </template>
      <template v-if="request.status !== 'pending'">
        <dt>상태</dt>
        <dd class="environment">
          <StatusBadge :status="request.status" />
          <template v-if="request.decided_at"> {{ request.decided_by?.username ?? '탈퇴한 사용자' }}, {{ formatDateTime(request.decided_at) }}</template>
          <span v-if="isSelfApproved" class="tag">본인 승인</span>
        </dd>
      </template>
      <template v-if="request.decision_note">
        <dt>결정 메모</dt>
        <dd class="purpose">{{ request.decision_note }}</dd>
      </template>
    </dl>

    <div v-if="request.is_outdated" class="stack outdated">
      <p class="small">판정 후 의존성 파일이나 팀 환경이 변경되었습니다.</p>
      <button class="btn" type="button" :disabled="isPending" @click="submit()">
        <span v-if="isPending" class="spinner" aria-hidden="true" /><AppIcon v-else name="refresh" />{{ isPending ? '판정하는 중' : '다시 판정' }}
      </button>
      <ErrorText v-if="message">{{ message }}</ErrorText>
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
              <span v-if="used.includes(name)" class="info-tag"><AppIcon name="check" :size="16" />사용 중</span>
              <button v-else class="btn btn--small" type="button" :disabled="request.requirement === name" @click="emit('request', name)">
                {{ name }} 요청하기
              </button>
            </li>
          </ul>
        </component>

    <AiExplanation target="package_request" :target-id="request.id" />

    <details v-if="detail.existing_reasons?.length" class="more">
      <summary>요청 전부터 있던 취약점: 패키지 {{ detail.existing_reasons.length }}개</summary>
      <p class="small muted">사용 중인 패키지의 문제이므로 이번 판정에서 제외했습니다.</p>
      <ul>
        <li v-for="reason in detail.existing_reasons" :key="reason.package" class="reason">
          <strong>{{ reason.package }}</strong>
          <EvidenceIds v-if="reason.evidence_ids?.length" :ids="reason.evidence_ids" />
        </li>
      </ul>
    </details>
    <details class="more">
      <summary>환경별 설치 결과</summary>
      <ul>
        <li v-for="(environment, index) in detail.environments ?? []" :key="index" class="environment">
          <span>
            {{ platformLabels([environment.platform]) || environment.platform }}, Python
            {{ environment.python_version }}
          </span>
          <StatusTag :tone="ENVIRONMENT_TONES[environment.status] ?? ENVIRONMENT_TONES.unknown">
            {{ ENVIRONMENT_LABELS[environment.status] ?? ENVIRONMENT_LABELS.unknown }}
          </StatusTag>
        </li>
      </ul>
      <p v-if="detail.resolved_version" class="small">확인한 버전: <strong>{{ detail.resolved_version }}</strong></p>
    </details>

    <RequestDecision v-if="request.status === 'pending'" class="decision" :request="request" :decide="decide">
      <button v-if="request.can_cancel" class="btn btn--text" type="button" :disabled="cancelling.isPending.value" @click="confirm.open()">요청 취소</button>
    </RequestDecision>

    <template v-if="request.can_cancel">
      <p v-if="request.status !== 'pending'">
        <button class="btn btn--text" type="button" :disabled="cancelling.isPending.value" @click="confirm.open()">요청 취소</button>
      </p>
      <ErrorText v-if="cancelling.message.value">{{ cancelling.message.value }}</ErrorText>
      <AppDialog ref="confirm" title="요청 취소">
        <p><code>{{ request.requirement }}</code> 요청을 취소할까요? 기록은 남습니다.</p>
        <div class="actions actions--end">
          <button class="btn" type="button" @click="confirm.close()">닫기</button>
          <button class="btn btn--danger" type="button" @click="confirm.close(); cancelling.submit()">요청 취소</button>
        </div>
      </AppDialog>
    </template>
  </article>
</template>

<style scoped>
.request-detail {
  overflow-wrap: anywhere;
}

/* 판정은 왼쪽 띠와 옅은 바탕으로만 보여준다. 색은 .v-판정 값이 정한다. */
.summary {
  padding: 12px 16px;
  border-radius: 8px;
  background: var(--v-bg);
}

.summary__verdict {
  color: var(--v);
}

.summary__line {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px 14px;
}

.summary__verdict {
  font-size: var(--fs-lead);
  font-weight: 800;
}

.summary__move {
  font-size: var(--fs-lead);
  font-weight: 700;
  color: var(--ink);
}

.info {
  font-size: var(--fs-small);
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

.install {
  margin-top: 6px;
}

.decision {
  padding-top: 16px;
  border-top: 1px solid var(--line);
}
</style>
