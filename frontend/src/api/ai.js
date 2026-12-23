import { ref } from 'vue'
import { aiKey, saveAiKey } from './aiKey'
import apiClient from './client'
import { parseApiError } from './errors'
import { currentUserId } from './session'

// 서버가 AI의 답을 기다리므로 공통 제한 시간보다 오래 걸린다.
const EXPLANATION_TIMEOUT = 120000
// 사용자의 키가 있으면 그 키로 부른다.
const AI_CALL = { timeout: EXPLANATION_TIMEOUT, aiKey: true }

// 저장하기 전의 값({ provider, model, key, owner })도 확인할 수 있다.
export const checkAiKey = (value) => apiClient.post('/ai/key-check/', null, { aiKey: value })

// 화면이 보내기 전에 멈춘 이유
const NOT_SENT = ['AI_KEY_OWNER', 'AI_KEY_HTTPS']
// 키나 모델이 틀렸다는 답. 그 밖의 실패는 키가 맞는지 알 수 없다.
const WRONG_KEY = ['AI_KEY_INVALID', 'AI_KEY_MODEL']

// 연결을 확인하고 저장한다. 틀린 키는 저장하지 않고, 확인하지 못한 키는 checked: false로 저장한다.
export async function registerAiKey({ provider, model, key, owner }) {
  const value = { provider, model, key: key.trim(), owner }
  let failure = null
  try {
    await checkAiKey(value)
  } catch (error) {
    failure = parseApiError(error)
    // 4xx는 확인이 끝나지 않았다는 뜻이 아니라 요청이 거절된 것이다(짧은 시간에 너무 많이 확인한 경우 등).
    const isUnknown = failure.status === null || failure.status >= 500
    if (NOT_SENT.includes(failure.code) || WRONG_KEY.includes(failure.code) || !isUnknown) {
      return { saved: false, message: failure.message }
    }
  }
  // 확인하는 사이에 다른 탭에서 계정이 바뀌었을 수 있다.
  if (currentUserId() !== owner) return { saved: false, message: '로그인한 계정이 변경되어 저장하지 않았습니다.' }
  saveAiKey({ ...value, checked: !failure })
  return { saved: true, checked: !failure, message: failure?.message ?? '' }
}

// 서버에 AI가 준비되지 않았어도 관리자가 끄지 않았다면 내 키로 쓸 수 있다.
export const canUseAi = (data) => data.enabled === true || (data.own_key_enabled === true && Boolean(aiKey.value))

let status = null

// 화면마다 다시 묻지 않도록 서버의 답은 한 번만 조회하고, 내 키가 있는지는 부를 때마다 본다. 실패하면 다음에 다시 조회한다.
export function isExplanationEnabled() {
  status ??= apiClient
    .get('/ai/status/')
    .then(({ data }) => data)
    .catch(() => {
      status = null
      return {}
    })
  return status.then(canUseAi)
}

// AI에 요청을 보낸 직후에 남은 횟수를 다시 본다.
const counted = (request) => request.finally(() => refreshAiUsage())

// target: 'analysis' 또는 'package_request'
export const createExplanation = (target, id) =>
  counted(apiClient.post('/ai/explanations/', { target, id }, AI_CALL))
// 이미 만든 설명. AI를 부르지 않고 횟수도 줄지 않는다. 없으면 null
export const getSavedExplanation = (target, id) =>
  apiClient.get('/ai/explanations/', { params: { target, id } }).then(({ data }) => data.explanation)

// 오늘(한국 시간 0시부터) 내가 AI를 쓴 횟수와 한도
export const getAiUsage = () => apiClient.get('/ai/usage/')

// 상단과 AI 버튼 옆이 함께 보는 남은 횟수
export const aiUsage = ref(null)
export async function refreshAiUsage() {
  try {
    const { data } = await getAiUsage()
    aiUsage.value = { ...data, enabled: canUseAi(data) }
  } catch {
    // 횟수를 알 수 없어도 AI 기능은 쓸 수 있다. 제한은 서버가 확인한다.
    aiUsage.value = null
  }
}

// 만들 서비스나 기능을 적으면 AI가 제안한다. 아무것도 저장하지 않는다.
export const suggestProjects = (text) =>
  counted(apiClient.post('/ai/project-ideas/', { text }, AI_CALL))
// 맞춤 추천의 근거: 내 프로젝트 이름 { projects }과 고를 수 있는 관심 분야 { interests }
export const getPersonalBasis = () => apiClient.get('/ai/personal-ideas/')
export const suggestPersonalProjects = (interests) =>
  counted(apiClient.post('/ai/personal-ideas/', { interests }, AI_CALL))
export const suggestPackages = (text, project) =>
  counted(apiClient.post('/ai/package-ideas/', { text, project }, AI_CALL))
