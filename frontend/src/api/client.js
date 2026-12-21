import axios from 'axios'

const baseURL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api'

const apiClient = axios.create({
  baseURL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// 인증 방식(JWT / Token / Session) 확정 후 요청·응답 인터셉터를 이곳에 추가한다.
export default apiClient
