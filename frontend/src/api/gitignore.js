import apiClient from './client'

export const listTemplates = () => apiClient.get('/gitignore/templates/')
export const buildGitignore = (keys) => apiClient.get('/gitignore/', { params: { templates: keys.join(',') } })
export const suggestTemplates = (projectId) => apiClient.get(`/gitignore/projects/${encodeURIComponent(projectId)}/`)
