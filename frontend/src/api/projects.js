import apiClient from './client'

const projectUrl = (id) => `/projects/${encodeURIComponent(id)}/`

export const listProjects = () => apiClient.get('/projects/')

let starters = null

// 용도별 패키지는 바뀌지 않으므로 한 번만 조회한다. 실패하면 다음에 다시 조회한다.
export function getStarters() {
  starters ??= apiClient
    .get('/projects/starters/')
    .then(({ data }) => data)
    .catch((error) => {
      starters = null
      throw error
    })
  return starters
}

export const createProject = (body) => apiClient.post('/projects/', body)
export const getProject = (id) => apiClient.get(projectUrl(id))
export const updateProject = (id, body) => apiClient.patch(projectUrl(id), body)
export const deleteProject = (id) => apiClient.delete(projectUrl(id))

export const listMembers = (id) => apiClient.get(`${projectUrl(id)}members/`)
export const addMember = (id, username) => apiClient.post(`${projectUrl(id)}members/`, { username })

export const searchMemberCandidates = (id, q) =>
  apiClient.get(`${projectUrl(id)}member-candidates/`, { params: { q } })

export function uploadDependencyFile(id, file) {
  const form = new FormData()
  form.append('file', file)
  return apiClient.post(`${projectUrl(id)}dependency-files/`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

// 분석, 판정, 승인은 외부 조회와 조합 계산을 동기로 실행해 공통 제한 시간보다 오래 걸린다.
const EVALUATION_TIMEOUT = 120000

export const listPackageRequests = (id) => apiClient.get(`${projectUrl(id)}package-requests/`)
export const createPackageRequest = (id, body) =>
  apiClient.post(`${projectUrl(id)}package-requests/`, body, { timeout: EVALUATION_TIMEOUT })
export const decidePackageRequest = (id, requestId, body) =>
  apiClient.patch(`${projectUrl(id)}package-requests/${requestId}/`, body, { timeout: EVALUATION_TIMEOUT })

export const getBaseline = (id, type) =>
  apiClient.get(`${projectUrl(id)}baseline/`, { params: { type } })

export const listAnalyses = (id) => apiClient.get(`${projectUrl(id)}analyses/`)
export const getAnalysis = (analysisId) => apiClient.get(`/analyses/${encodeURIComponent(analysisId)}/`)
// 분석 결과를 정리한 Markdown 보고서
export const getAnalysisReport = (analysisId) =>
  apiClient.get(`/analyses/${encodeURIComponent(analysisId)}/report/`, { responseType: 'blob' })
export const runAnalysis = (id) =>
  apiClient.post(`${projectUrl(id)}analyses/`, {}, { timeout: EVALUATION_TIMEOUT })
// 고정하지 않은 패키지의 고정 버전 추천. AI가 실패해도 200이며 아무것도 저장하지 않는다.
// useAi가 false이면 AI 사용 횟수를 쓰지 않고 규칙으로만 고른다.
export const recommendPins = (id, dependencyFile, { useAi = true } = {}) =>
  apiClient.post(`${projectUrl(id)}recommendations/pins/`, { dependency_file: dependencyFile, use_ai: useAi }, { timeout: EVALUATION_TIMEOUT })
