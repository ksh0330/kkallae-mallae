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
