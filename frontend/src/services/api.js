import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
});

// Request interceptor to add token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor to handle errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authAPI = {
  login: (email, password) => 
    api.post('/auth/login', { email, password }),
  
  register: (userData) => 
    api.post('/auth/register', userData),
};

// Posts API
export const postsAPI = {
  getPosts: () => 
    api.get('/posts'),
  
  createPost: (postData) => 
    api.post('/posts', postData),
  
  toggleLike: (postId) => 
    api.post(`/posts/${postId}/like`),
  
  createComment: (postId, commentData) => 
    api.post(`/posts/${postId}/comments`, commentData),
  
  getComments: (postId) => 
    api.get(`/posts/${postId}/comments`),
};

// Users API
export const usersAPI = {
  getCurrentUser: () => 
    api.get('/users/me'),
  
  getUser: (userId) => 
    api.get(`/users/${userId}`),
};

export default api;