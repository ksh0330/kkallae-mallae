import apiClient from './client'

export const listTemplates = () => apiClient.get('/gitignore/templates/')
// options: { keys, packages, venv, envAdd, envRemove }
const params = ({ keys, packages, venv, envAdd, envRemove }) => ({
  templates: keys.join(','), ...(packages.length && { packages: packages.join(',') }), ...(venv && { venv }),
  ...(envAdd.length && { env_add: envAdd.join(',') }), ...(envRemove.length && { env_remove: envRemove.join(',') }),
})

export const buildGitignore = (options) => apiClient.get('/gitignore/', { params: params(options) })
// .gitignore와 .env.example을 묶은 zip
export const downloadGitignore = (options) =>
  apiClient.get('/gitignore/download/', { params: params(options), responseType: 'blob' })
export const suggestTemplates = (projectId) => apiClient.get(`/gitignore/projects/${encodeURIComponent(projectId)}/`)
