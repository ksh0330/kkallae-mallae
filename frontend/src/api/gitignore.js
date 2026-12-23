import apiClient from './client'

export const listTemplates = () => apiClient.get('/gitignore/templates/')
const params = (keys, packages) => ({ templates: keys.join(','), ...(packages.length && { packages: packages.join(',') }) })

export const buildGitignore = (keys, packages) => apiClient.get('/gitignore/', { params: params(keys, packages) })
// .gitignore와 .env.example을 묶은 zip
export const downloadGitignore = (keys, packages) =>
  apiClient.get('/gitignore/download/', { params: params(keys, packages), responseType: 'blob' })
export const suggestTemplates = (projectId) => apiClient.get(`/gitignore/projects/${encodeURIComponent(projectId)}/`)
