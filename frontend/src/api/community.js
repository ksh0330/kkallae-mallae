import apiClient from './client'

const postUrl = (id) => `/community/posts/${encodeURIComponent(id)}/`

export const listPosts = (params) => apiClient.get('/community/posts/', { params })
export const createPost = (body) => apiClient.post('/community/posts/', body)
export const getPost = (id) => apiClient.get(postUrl(id))
export const updatePost = (id, body) => apiClient.patch(postUrl(id), body)
export const deletePost = (id) => apiClient.delete(postUrl(id))

export const addComment = (id, body) => apiClient.post(`${postUrl(id)}comments/`, { body })
export const deleteComment = (id, commentId) => apiClient.delete(`${postUrl(id)}comments/${commentId}/`)

export const setLike = (id, isLiked) => apiClient[isLiked ? 'put' : 'delete'](`${postUrl(id)}like/`)
