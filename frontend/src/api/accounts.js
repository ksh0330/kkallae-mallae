import apiClient from './client'

export const register = (body) => apiClient.post('/accounts/register/', body, { skipAuth: true })
export const login = (body) => apiClient.post('/accounts/login/', body, { skipAuth: true })
export const logout = () => apiClient.post('/accounts/logout/', null, { timeout: 5000, skipWake: true })
export const fetchMe = () => apiClient.get('/accounts/me/')
export const updateMe = (body) => apiClient.patch('/accounts/me/', body)
export const changePassword = (body) => apiClient.post('/accounts/me/password/', body)
