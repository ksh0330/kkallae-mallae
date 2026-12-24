import { ref } from 'vue'
import { currentUserId } from './session'

// 사용자가 가져온 AI 키. 이 탭의 sessionStorage에만 두고, AI를 부르는 요청에만 헤더로 보낸다.
// owner는 키를 등록한 사용자의 id, checked는 연결을 확인했는지이다. 지금 로그인한 사람의 키가 아니면 바로 지운다.
const STORAGE_KEY = 'depverdict_ai_key'

// 서버의 목록(backend/explanations/providers.py)과 같아야 한다. 각 회사의 첫 모델이 기본값이다.
export const AI_PROVIDERS = [
  {
    value: 'gms',
    label: 'GMS',
    models: [
      { value: 'gpt-6-luna', label: 'GPT-6 Luna (빠름)' },
      { value: 'gpt-6-sol', label: 'GPT-6 Sol' },
      { value: 'gpt-6.1-sol', label: 'GPT-6.1 Sol' },
      { value: 'gpt-6-astra', label: 'GPT-6 Astra (정교함)' },
    ],
  },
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

const isMine = (value) => Boolean(value?.owner) && value.owner === currentUserId()

function load() {
  try {
    const value = JSON.parse(sessionStorage.getItem(STORAGE_KEY))
    if (isMine(value)) return value
  } catch {
    // 읽을 수 없는 값은 아래에서 지운다.
  }
  sessionStorage.removeItem(STORAGE_KEY)
  return null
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

// 로그인한 사람이 바뀌었으면 앞사람의 키를 지운다.
export function dropForeignAiKey() {
  if (aiKey.value && !isMine(aiKey.value)) removeAiKey()
}

const LOCAL_HOSTS = ['localhost', '127.0.0.1', '[::1]']
const isPrivate = (url) => url.protocol === 'https:' || LOCAL_HOSTS.includes(url.hostname)

// 보내기 직전에 부른다. 화면이나 서버 주소가 HTTPS가 아니면(이 컴퓨터 안은 제외) 키를 보내지 않는다.
// 지금 로그인한 사람의 키가 아니면 지우고 요청을 멈춘다.
// 키 없이 그대로 보내면 화면에는 "내 키"인데 하루 횟수가 줄어들기 때문이다.
export function aiKeyHeaders(value, apiUrl) {
  const page = new URL(window.location.href)
  if (![page, new URL(apiUrl, page)].every(isPrivate)) {
    const notice = '본인 AI 키는 HTTPS 주소에서만 쓸 수 있습니다. 주소가 https://로 시작하는지 확인해 주세요.'
    throw Object.assign(new Error(notice), { code: 'AI_KEY_HTTPS', notice })
  }
  if (!isMine(value)) {
    removeAiKey()
    const notice = '로그인한 계정이 변경되어 AI 키를 지우고 요청을 보내지 않았습니다. 다시 누르면 키 없이 하루 횟수를 씁니다.'
    throw Object.assign(new Error(notice), { code: 'AI_KEY_OWNER', notice })
  }
  return { 'X-AI-Provider': value.provider, 'X-AI-Model': value.model, 'X-AI-Key': value.key }
}
