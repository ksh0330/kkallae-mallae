import apiClient from './client'

const postUrl = (id) => `/community/posts/${encodeURIComponent(id)}/`

export const listPosts = (params) => apiClient.get('/community/posts/', { params })
export const searchVulnerabilities = (params) => apiClient.get('/community/vulnerabilities/', { params })
export const createPost = (body) => apiClient.post('/community/posts/', body)
export const getPost = (id) => apiClient.get(postUrl(id))
export const updatePost = (id, body) => apiClient.patch(postUrl(id), body)
export const deletePost = (id) => apiClient.delete(postUrl(id))

// parent는 대댓글을 달 댓글의 id. 대댓글에는 다시 대댓글을 달 수 없다.
export const addComment = (id, body, parent = null) => apiClient.post(`${postUrl(id)}comments/`, { body, parent })
export const updateComment = (id, commentId, body) => apiClient.patch(`${postUrl(id)}comments/${commentId}/`, { body })
export const deleteComment = (id, commentId) => apiClient.delete(`${postUrl(id)}comments/${commentId}/`)

export const setLike = (id, isLiked) => apiClient[isLiked ? 'put' : 'delete'](`${postUrl(id)}like/`)
