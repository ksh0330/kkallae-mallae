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

// source는 분석 결과의 버전을 적용해 만든 파일이면 'version'
export function uploadDependencyFile(id, file, source) {
  const form = new FormData()
  form.append('file', file)
  if (source) form.append('source', source)
  return apiClient.post(`${projectUrl(id)}dependency-files/`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

// 분석, 판정, 승인은 외부 조회와 조합 계산을 동기로 실행해 공통 제한 시간보다 오래 걸린다.
const EVALUATION_TIMEOUT = 120000

export const listDependencyFiles = (id) => apiClient.get(`${projectUrl(id)}dependency-files/`)
export const getDependencyFile = (id, fileId) => apiClient.get(`${projectUrl(id)}dependency-files/${fileId}/`)
export const restoreDependencyFile = (id, fileId) =>
  apiClient.post(`${projectUrl(id)}dependency-files/${fileId}/restore/`)

export const listPackageRequests = (id) => apiClient.get(`${projectUrl(id)}package-requests/`)
export const createPackageRequest = (id, body) =>
  apiClient.post(`${projectUrl(id)}package-requests/`, body, { timeout: EVALUATION_TIMEOUT })
export const decidePackageRequest = (id, requestId, body) =>
  apiClient.patch(`${projectUrl(id)}package-requests/${requestId}/`, body, { timeout: EVALUATION_TIMEOUT })

export const cancelPackageRequest = (id, requestId) =>
  apiClient.post(`${projectUrl(id)}package-requests/${requestId}/cancel/`)

export const reevaluatePackageRequest = (id, requestId) =>
  apiClient.post(`${projectUrl(id)}package-requests/${requestId}/reevaluate/`, {}, { timeout: EVALUATION_TIMEOUT })

// 문제가 있는 요청 대신 쓸 버전이나 패키지 하나. 아무것도 저장하지 않는다.
export const recommendReplacement = (id, requestId) =>
  apiClient.post(`${projectUrl(id)}package-requests/${requestId}/recommendation/`, {}, { timeout: EVALUATION_TIMEOUT, aiKey: true })
// 함께 분석하는 파일에서 뺀다. 기록은 남는다.
export const removeDependencyFile = (id, fileId) => apiClient.delete(`${projectUrl(id)}dependency-files/${fileId}/`)

// pyproject.toml에서 프로젝트를 만들 때 채울 값을 읽는다. 저장하지 않는다.
export function readPyproject(file) {
  const form = new FormData()
  form.append('file', file)
  return apiClient.post('/projects/pyproject-info/', form, { headers: { 'Content-Type': 'multipart/form-data' } })
}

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
export const recommendPins = (id, dependencyFile) =>
  apiClient.post(`${projectUrl(id)}recommendations/pins/`, { dependency_file: dependencyFile }, { timeout: EVALUATION_TIMEOUT, aiKey: true })

// 고른 버전 { 패키지: 버전 }을 분석한 파일 모두에 적용해 저장한다. 분석은 따로 실행한다.
export function applyToFiles(analysisId, versions) {
  return apiClient.post(`/analyses/${analysisId}/apply/`, { versions })
}
