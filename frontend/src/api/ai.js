import apiClient from './client'

// 서버가 AI의 답을 기다리므로 공통 제한 시간보다 오래 걸린다.
const EXPLANATION_TIMEOUT = 120000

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

// target: 'analysis' 또는 'package_request'
export const createExplanation = (target, id) =>
  apiClient.post('/ai/explanations/', { target, id }, { timeout: EXPLANATION_TIMEOUT })
