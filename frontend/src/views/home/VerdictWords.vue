<script setup>
import { VERDICTS } from '../projects/requests/verdicts'

const texts = {
  block: '없는 패키지이거나 악성 코드로 보고된 패키지입니다. 승인할 수 없습니다.',
  review: '알려진 보안 문제가 남거나 함께 설치되지 않는 환경이 있습니다. 팀이 보고 정합니다.',
  unknown: '정보를 가져오지 못했습니다. 문제가 없다는 뜻이 아닙니다.',
  pass: '확인한 범위에서 걸리는 점이 없습니다. 안전을 보장한다는 뜻은 아닙니다.',
}
</script>

<template>
  <dl class="words">
    <div v-for="{ value, label, icon } in VERDICTS" :key="value" class="words__row" :class="`v-${value}`">
      <dt class="home-rise">
        <svg viewBox="0 0 16 16" fill="currentColor" fill-rule="evenodd" aria-hidden="true"><path :d="icon" /></svg>
        {{ label }}
      </dt>
      <dd class="home-rise">{{ texts[value] }}</dd>
    </div>
  </dl>
</template>

<style scoped>
.words__row { display: grid; gap: 8px; padding-block: clamp(20px, 3vw, 36px); border-top: 1px solid var(--line); }
dt { display: flex; align-items: center; gap: .3em; color: var(--v); font-size: clamp(40px, 7vw, 92px); line-height: 1.1; font-weight: 800; letter-spacing: -0.04em; }
dt svg { width: .62em; height: .62em; flex: none; }
dd { text-wrap: pretty; font-size: clamp(17px, 1.6vw, 21px); }
@media (min-width: 900px) { .words__row { grid-template-columns: 1.3fr 1fr; align-items: center; gap: 40px; } }
</style>
