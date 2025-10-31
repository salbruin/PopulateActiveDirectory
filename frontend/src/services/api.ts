import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

export const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export const caseService = {
  list: () => api.get('/cases'),
  get: (id: string) => api.get(`/cases/${id}`),
  create: (data: any) => api.post('/cases', data),
  update: (id: string, data: any) => api.put(`/cases/${id}`, data),
  delete: (id: string) => api.delete(`/cases/${id}`),
};

export const aiService = {
  analyzeDocument: (data: any) => api.post('/ai/analyze-document', data),
  getCaseRecommendations: (data: any) => api.post('/ai/case-recommendations', data),
  researchCaseLaw: (data: any) => api.post('/ai/case-law-research', data),
  generateDocument: (data: any) => api.post('/ai/generate-document', data),
  chat: (data: any) => api.post('/ai/chat', data),
};

export const documentService = {
  list: (caseId: string) => api.get(`/documents?case_id=${caseId}`),
  upload: (formData: FormData) => api.post('/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }),
  download: (id: string) => api.get(`/documents/${id}/download`, { responseType: 'blob' }),
};
