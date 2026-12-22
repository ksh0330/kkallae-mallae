import apiClient from './client'

const projectUrl = (id) => `/projects/${encodeURIComponent(id)}/`

export const listProjects = () => apiClient.get('/projects/')
export const createProject = (body) => apiClient.post('/projects/', body)
export const getProject = (id) => apiClient.get(projectUrl(id))
export const updateProject = (id, body) => apiClient.patch(projectUrl(id), body)
export const deleteProject = (id) => apiClient.delete(projectUrl(id))

export const listMembers = (id) => apiClient.get(`${projectUrl(id)}members/`)
export const addMember = (id, username) => apiClient.post(`${projectUrl(id)}members/`, { username })

export function uploadDependencyFile(id, file) {
  const form = new FormData()
  form.append('file', file)
  return apiClient.post(`${projectUrl(id)}dependency-files/`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

// 판정에 외부 조회와 조합 계산이 들어가 오래 걸릴 수 있다.
const EVALUATION_TIMEOUT = 60000

export const listPackageRequests = (id) => apiClient.get(`${projectUrl(id)}package-requests/`)
export const createPackageRequest = (id, body) =>
  apiClient.post(`${projectUrl(id)}package-requests/`, body, { timeout: EVALUATION_TIMEOUT })
export const decidePackageRequest = (id, requestId, body) =>
  apiClient.patch(`${projectUrl(id)}package-requests/${requestId}/`, body)

export const getBaseline = (id, type) =>
  apiClient.get(`${projectUrl(id)}baseline/`, { params: { type } })
