import { ref } from 'vue'

// 사용자가 가져온 AI 키. 이 탭의 sessionStorage에만 두고, AI를 부르는 요청에만 헤더로 보낸다.
// owner는 저장할 때의 로그인 토큰이다. 다른 탭에서 계정이 바뀌면 그 계정의 요청에는 싣지 않는다.
const STORAGE_KEY = 'depverdict_ai_key'

// 서버의 목록(backend/explanations/providers.py)과 같아야 한다. 각 회사의 첫 모델이 기본값이다.
export const AI_PROVIDERS = [
  {
    value: 'openai',
    label: 'OpenAI',
    models: [
      { value: 'gpt-6-luna', label: 'GPT-6 Luna (빠름)' },
      { value: 'gpt-6.2-sol', label: 'GPT-6.2 Sol' },
      { value: 'gpt-6.3-astra', label: 'GPT-6.3 Astra (정교함)' },
    ],
  },
  {
    value: 'anthropic',
    label: 'Claude',
    models: [
      { value: 'claude-haiku-5-5', label: 'Claude Haiku 5.5 (빠름)' },
      { value: 'claude-sonnet-5-6', label: 'Claude Sonnet 5.6' },
      { value: 'claude-opus-5-6', label: 'Claude Opus 5.6 (정교함)' },
    ],
  },
  {
    value: 'gemini',
    label: 'Gemini',
    models: [
      { value: 'gemini-3.5-flash-lite', label: 'Gemini 3.5 Flash-Lite (빠름)' },
      { value: 'gemini-3.8-flash', label: 'Gemini 3.8 Flash' },
      { value: 'gemini-4-carbon', label: 'Gemini 4 Carbon (정교함)' },
    ],
  },
]

function load() {
  try {
    return JSON.parse(sessionStorage.getItem(STORAGE_KEY))
  } catch {
    return null
  }
}

export const aiKey = ref(load())

export function saveAiKey(value) {
  aiKey.value = value
  sessionStorage.setItem(STORAGE_KEY, JSON.stringify(value))
}

export function removeAiKey() {
  aiKey.value = null
  sessionStorage.removeItem(STORAGE_KEY)
}

export const aiKeyHeaders = ({ provider, model, key }) => ({
  'X-AI-Provider': provider,
  'X-AI-Model': model,
  'X-AI-Key': key,
})
