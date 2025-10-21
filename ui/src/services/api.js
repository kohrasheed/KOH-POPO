import axios from 'axios';
import { message } from 'antd';

// Create axios instance
const api = axios.create({
  baseURL: process.env.REACT_APP_API_BASE_URL || '/api/v1',
  timeout: 30000,
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => {
    return response;
  },
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    } else if (error.response?.status >= 500) {
      message.error('Server error. Please try again later.');
    } else if (error.response?.data?.detail) {
      message.error(error.response.data.detail);
    }
    return Promise.reject(error);
  }
);

// Auth API
export const auth = {
  login: (username, password) => 
    api.post('/auth/token', { username, password }),
  
  getCurrentUser: () => 
    api.get('/auth/me'),
};

// Captures API
export const captures = {
  upload: (file, project) => {
    const formData = new FormData();
    formData.append('file', file);
    if (project) {
      formData.append('project', project);
    }
    return api.post('/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
  },
  
  list: (params = {}) => 
    api.get('/captures', { params }),
};

// Scans API
export const scans = {
  start: (scanData) => 
    api.post('/scan', scanData),
  
  getStatus: (runId) => 
    api.get(`/runs/${runId}/status`),
  
  getFindings: (runId) => 
    api.get(`/runs/${runId}/findings`),
  
  list: (params = {}) => 
    api.get('/runs', { params }),
};

// Findings API
export const findings = {
  list: (params = {}) => 
    api.get('/findings', { params }),
  
  update: (findingId, data) => 
    api.put(`/findings/${findingId}`, data),
  
  export: (runId, format) => 
    api.get(`/runs/${runId}/findings/export`, { 
      params: { format },
      responseType: format === 'pdf' ? 'blob' : 'json'
    }),
};

// Plugins API
export const plugins = {
  list: () => 
    api.get('/plugins'),
  
  install: (pluginData) => 
    api.post('/plugins', pluginData),
};

// Files API
export const files = {
  get: (filePath) => 
    api.get(`/files/${filePath}`, { responseType: 'blob' }),
};

// Dashboard/Stats API
export const stats = {
  getDashboard: () => 
    api.get('/stats/dashboard'),
  
  getMetrics: (timeRange) => 
    api.get('/stats/metrics', { params: { timeRange } }),
};

export default api;