import axios from 'axios'

export const AUTH_TOKEN_STORAGE_KEY = 'depverdict_auth_token'

const baseURL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api'

const apiClient = axios.create({
  baseURL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// DRF TokenAuthentication 헤더 자동 첨부
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem(AUTH_TOKEN_STORAGE_KEY)
  if (token) {
    config.headers.Authorization = `Token ${token}`
  }
  return config
})

export default apiClient
