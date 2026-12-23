<script setup>
import AppIcon from '@/components/AppIcon.vue'
import { vReveal } from '@/composables/reveal'

// 실제 서비스가 계산한 값이다 (2026-12-23, PyPI와 OSV). 화면 캡처 대신 글자로 그려 확대해도 흐려지지 않는다.
const rows = [
  { name: 'django', now: '5.2.9', next: '5.2.20' },
  { name: 'requests', now: '2.32.3', next: '2.33.0' },
  { name: 'urllib3', now: '2.5.0', next: '2.8.0' },
]
</script>

<template>
  <figure v-reveal class="result">
    <figcaption class="result__head">
      <AppIcon name="alert" />패키지 3개에서 알려진 취약점 발견
    </figcaption>
    <table>
      <thead>
        <tr><th scope="col">패키지</th><th scope="col">지금 버전</th><th scope="col">바꿀 버전 후보</th></tr>
      </thead>
      <tbody>
        <tr v-for="row in rows" :key="row.name">
          <th scope="row">{{ row.name }}</th>
          <td class="result__now">{{ row.now }}</td>
          <td class="result__next">{{ row.next }}</td>
        </tr>
      </tbody>
    </table>
    <p class="result__note">후보 버전에서 코드가 그대로 동작하는지는 테스트로 확인해야 합니다.</p>
  </figure>
</template>

<style scoped>
.result { width: min(100%, 760px); margin: 0 auto; overflow: hidden; border: 1px solid var(--line); border-radius: var(--radius-card); background: var(--ground); text-align: center; }
.result__head { display: flex; align-items: center; justify-content: center; gap: 8px; padding: 14px; background: var(--block-bg); color: var(--block); font-weight: 700; }
table { width: 100%; border-collapse: collapse; table-layout: fixed; }
th, td { padding: 14px 8px; border-bottom: 1px solid var(--line); overflow-wrap: anywhere; font-variant-numeric: tabular-nums; }
thead th { color: var(--ink-2); font-size: var(--fs-small); }
.result__now { background: #ffebe9; }
.result__next { background: #dafbe1; font-weight: 800; }
.result__note { margin: 0; padding: 12px; color: var(--ink-2); font-size: var(--fs-small); }
</style>
