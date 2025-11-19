import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
});

// Interceptor para agregar el token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const authAPI = {
  login: (email, password) => api.post('/auth/login', { email, password }),
  register: (userData) => api.post('/auth/register', userData),
};

export const postsAPI = {
  getPosts: () => api.get('/posts'),
  createPost: (postData) => api.post('/posts', postData),
  toggleLike: (postId) => api.post(`/posts/${postId}/like`),
  createComment: (postId, commentData) => api.post(`/posts/${postId}/comments`, commentData),
  getComments: (postId) => api.get(`/posts/${postId}/comments`),
};

export default api;