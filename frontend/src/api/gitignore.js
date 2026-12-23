import apiClient from './client'

export const listTemplates = () => apiClient.get('/gitignore/templates/')
const params = (keys, packages, venv) => ({
  templates: keys.join(','), ...(packages.length && { packages: packages.join(',') }), ...(venv && { venv }),
})

export const buildGitignore = (keys, packages, venv) => apiClient.get('/gitignore/', { params: params(keys, packages, venv) })
// .gitignore와 .env.example을 묶은 zip
export const downloadGitignore = (keys, packages, venv) =>
  apiClient.get('/gitignore/download/', { params: params(keys, packages, venv), responseType: 'blob' })
export const suggestTemplates = (projectId) => apiClient.get(`/gitignore/projects/${encodeURIComponent(projectId)}/`)
