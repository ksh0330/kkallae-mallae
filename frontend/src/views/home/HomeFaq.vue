<script setup>
const QUESTIONS = [
  ['로그인하지 않아도 쓸 수 있나요?', '패키지 검색, 커뮤니티 읽기, .gitignore 만들기는 바로 쓸 수 있습니다. 프로젝트 분석은 로그인이 필요합니다.'],
  ['어떤 파일을 올릴 수 있나요?', 'requirements.txt, pyproject.toml, uv.lock 같은 Python 의존성 파일을 올립니다.'],
  ['취약점이 없으면 안전한가요?', '아닙니다. 공개된 취약점만 확인합니다. 바꿀 버전도 후보이므로 코드가 동작하는지는 테스트해야 합니다.'],
  ['판정은 AI가 하나요?', '아닙니다. PyPI와 OSV의 데이터로 판정합니다. AI는 추천과 쉬운 설명을 맡습니다.'],
  ['AI는 몇 번이나 쓸 수 있나요?', '계정마다 24시간 한도가 있습니다. 남은 횟수는 로그인하면 화면 위에 보입니다.'],
]
</script>

<template>
  <div class="faq">
    <details v-for="[question, answer] in QUESTIONS" :key="question">
      <summary>{{ question }}</summary>
      <p>{{ answer }}</p>
    </details>
  </div>
</template>

<style scoped>
.faq { width: min(100%, 880px); margin-inline: auto; border-top: 1px solid var(--line); }
details { border-bottom: 1px solid var(--line); }
summary { padding: 20px 4px; font-size: var(--fs-lead); font-weight: 700; cursor: pointer; }
summary:hover { color: var(--brand); }
p { margin: 0; padding: 0 4px 20px; color: var(--ink-2); }
details[open] p { animation: open 0.3s ease-out; }
@keyframes open { from { opacity: 0; transform: translateY(-6px); } }
@media (prefers-reduced-motion: reduce) { details[open] p { animation: none; } }
</style>
