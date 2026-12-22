import apiClient from './client'

const packageUrl = (name) => `/packages/${encodeURIComponent(name)}/`
// 프로젝트를 고르면 후보마다 조합을 계산하므로 공통 제한 시간(15초)보다 오래 걸릴 수 있다.
const ALTERNATIVES_TIMEOUT = 60000

export const listPackages = (params) => apiClient.get('/packages/', { params })
export const getPackage = (name) => apiClient.get(packageUrl(name))
export const listAlternatives = (name, project) =>
  apiClient.get(`${packageUrl(name)}alternatives/`, {
    params: project ? { project } : {},
    timeout: ALTERNATIVES_TIMEOUT,
  })
