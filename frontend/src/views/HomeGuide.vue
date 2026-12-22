<script setup>
import VerdictLabel from './projects/requests/VerdictLabel.vue'

const steps = [
  {
    title: '프로젝트를 만들고 파일을 올립니다',
    text: '팀이 쓰는 Python 버전과 운영체제를 고르고 requirements.txt를 올립니다.',
  },
  {
    title: 'AI가 추천한 패키지를 요청합니다',
    text: 'AI가 알려준 설치 명령을 한 줄 붙여 넣고, 필요한 이유를 적습니다. 한 번에 패키지 하나씩 요청합니다.',
  },
  {
    title: '판정을 보고 팀원이 결정합니다',
    text: '함께 설치되는지, 알려진 취약점이 남는지 확인하고 승인하거나 거절합니다.',
  },
  {
    title: '팀 기준을 내보냅니다',
    text: '승인된 패키지가 반영된 constraints.txt를 내려받고, AGENTS.md 문구를 복사해 팀원과 AI가 함께 씁니다.',
  },
]

const meanings = [
  { value: 'block', text: '패키지나 조건에 맞는 버전이 없거나, 악성으로 보고되었습니다. 승인할 수 없습니다.' },
  {
    value: 'review',
    text: '취약점이 남거나, 함께 설치되지 않는 환경이 있거나, 막 나온 버전이거나, 인기 패키지와 이름이 비슷합니다.',
  },
  { value: 'unknown', text: '외부 조회에 실패했거나 계산할 수 없습니다. 문제가 없다는 뜻이 아닙니다.' },
  { value: 'pass', text: '확인한 범위에서 걸리는 점이 없습니다. 안전을 보장한다는 뜻은 아닙니다.' },
]
</script>

<template>
  <section class="section stack">
    <h2 class="h2">사용 방법</h2>
    <ol class="steps">
      <li v-for="step in steps" :key="step.title">
        <strong>{{ step.title }}</strong>
        <span class="muted">{{ step.text }}</span>
      </li>
    </ol>
  </section>

  <section class="section stack">
    <h2 class="h2">판정 네 가지</h2>
    <dl class="means">
      <template v-for="{ value, text } in meanings" :key="value">
        <dt>
          <span class="tag" :class="`v-${value}`"><VerdictLabel :value="value" /></span>
        </dt>
        <dd>{{ text }}</dd>
      </template>
    </dl>
  </section>
</template>
