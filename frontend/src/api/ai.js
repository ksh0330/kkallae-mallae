import { ref } from 'vue'
import apiClient from './client'

// 서버가 AI의 답을 기다리므로 공통 제한 시간보다 오래 걸린다.
const EXPLANATION_TIMEOUT = 120000
// 사용자의 키가 있으면 그 키로 부른다.
const AI_CALL = { timeout: EXPLANATION_TIMEOUT, aiKey: true }

// 저장하기 전의 값({ provider, model, key })도 확인할 수 있다.
export const checkAiKey = (value) => apiClient.post('/ai/key-check/', null, { aiKey: value })

let status = null

// 화면마다 다시 묻지 않도록 한 번만 조회한다. 실패하면 다음에 다시 조회한다.
export function isExplanationEnabled() {
  status ??= apiClient
    .get('/ai/status/')
    .then(({ data }) => data.enabled === true)
    .catch(() => {
      status = null
      return false
    })
  return status
}

// AI에 요청을 보낸 직후에 남은 횟수를 다시 본다.
const counted = (request) => request.finally(() => refreshAiUsage())

// target: 'analysis' 또는 'package_request'
export const createExplanation = (target, id) =>
  counted(apiClient.post('/ai/explanations/', { target, id }, AI_CALL))

// 최근 24시간 동안 내가 AI를 쓴 횟수와 한도
export const getAiUsage = () => apiClient.get('/ai/usage/')

// 상단과 AI 버튼 옆이 함께 보는 남은 횟수
export const aiUsage = ref(null)
export async function refreshAiUsage() {
  try {
    aiUsage.value = (await getAiUsage()).data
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
