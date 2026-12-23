<script setup>
import { ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import { showToast } from '@/composables/useToast'

// .env.example에 넣을 환경 변수 이름을 고르거나 직접 더하고 뺀다. 값은 받지 않는다.
const SERVICES = [
  { key: 'service:kakao', label: '카카오' },
  { key: 'service:naver', label: '네이버' },
  { key: 'service:naver-map', label: '네이버 지도' },
  { key: 'service:google-login', label: '구글 로그인' },
  { key: 'service:google-maps', label: '구글 지도' },
  { key: 'service:gms', label: 'GMS' },
  { key: 'openai', label: 'OpenAI' },
  { key: 'anthropic', label: 'Claude' },
  { key: 'google-genai', label: 'Gemini' },
  { key: 'psycopg', label: 'PostgreSQL' },
  { key: 'dj-database-url', label: 'DB 주소' },
  { key: 'boto3', label: 'AWS' },
]
const NAME = /^[A-Za-z_][A-Za-z0-9_]{0,63}$/

const presets = defineModel('presets', { type: Array, required: true })
const added = defineModel('added', { type: Array, required: true })
const removed = defineModel('removed', { type: Array, required: true })
// 지금 만든 .env.example에 든 이름
defineProps({ names: { type: Array, required: true } })
const text = ref('')

function toggle(key) {
  presets.value = presets.value.includes(key) ? presets.value.filter((item) => item !== key) : [...presets.value, key]
}

function add() {
  // "이름=값"을 붙여 넣어도 값은 버린다.
  const name = text.value.split('=')[0].trim().toUpperCase()
  if (!name) return
  if (!NAME.test(name)) return showToast('영문, 숫자, 밑줄로 이름만 적어 주세요.', { failed: true })
  removed.value = removed.value.filter((item) => item !== name)
  if (!added.value.includes(name)) added.value = [...added.value, name]
  text.value = ''
}

function remove(name) {
  if (added.value.includes(name)) added.value = added.value.filter((item) => item !== name)
  else removed.value = [...removed.value, name]
}
</script>

<template>
  <div class="stack">
    <h3 class="h3">.env.example 변수</h3>
    <div class="toggles" role="group" aria-label="쓰는 서비스">
      <button v-for="service in SERVICES" :key="service.key" class="toggle" type="button" :aria-pressed="presets.includes(service.key)" @click="toggle(service.key)">
        {{ service.label }}
      </button>
    </div>
    <ul v-if="names.length" class="names">
      <li v-for="name in names" :key="name">
        <code>{{ name }}</code>
        <button type="button" :aria-label="`${name} 빼기`" @click="remove(name)"><AppIcon name="close" :size="16" /></button>
      </li>
    </ul>
    <p v-if="removed.length" class="small muted">
      뺀 변수 {{ removed.length }}개
      <button class="btn btn--small btn--text" type="button" @click="removed = []">되돌리기</button>
    </p>
    <form class="line" @submit.prevent="add">
      <label class="sr-only" for="gitignore-env">환경 변수 이름</label>
      <input id="gitignore-env" v-model="text" class="input" maxlength="200" autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="변수 이름 (예: KAKAO_API_KEY)" />
      <button class="btn" type="submit" :disabled="!text.trim()">추가</button>
    </form>
  </div>
</template>

<style scoped>
.line { display: flex; gap: 8px; }
.line .btn { flex: none; }
.names li { display: flex; align-items: center; justify-content: space-between; gap: 12px; border-bottom: 1px solid var(--line); }
.names code { overflow-wrap: anywhere; }
.names button { display: inline-flex; flex: none; align-items: center; justify-content: center; width: 44px; height: 44px; border: 0; background: none; color: var(--ink-2); cursor: pointer; }
.names button:hover { color: var(--ink); }
</style>
