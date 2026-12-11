import axios, { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from 'axios'
import { useAuthStore } from '@/store/authStore'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000/api/v1'

export interface PendingRegistration {
  id: number
  email: string
  display_name: string
  role: string
  usn?: string
  department?: string
  created_at?: string
}

class ApiClient {
  private client: AxiosInstance

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
      },
      withCredentials: true,
    })

    // Request interceptor to add CSRF token header for session-based auth
    this.client.interceptors.request.use(
      (config: InternalAxiosRequestConfig) => {
        const csrfToken = useAuthStore.getState().csrfToken
        if (csrfToken && config.headers) {
          config.headers['X-CSRF-Token'] = csrfToken
        }
        return config
      },
      (error) => Promise.reject(error)
    )

    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      async (error: AxiosError) => {
        const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean }
        const requestUrl = originalRequest.url ?? ''
        const isAuthenticationRequest =
          requestUrl.includes('/auth/login') || requestUrl.includes('/auth/register')

        if (error.response?.status === 401 && !originalRequest._retry && !isAuthenticationRequest) {
          originalRequest._retry = true
          // Token expired, clear auth
          useAuthStore.getState().clearAuth()
          window.location.href = '/login'
        }

        return Promise.reject(error)
      }
    )
  }

  // Auth
  async login(email: string, password: string) {
    const response = await this.client.post('/auth/login', { email, password })
    return response.data
  }

  async register(data: { email: string; password: string; display_name: string; role?: string }) {
    const response = await this.client.post('/auth/register', data)
    return response.data
  }

  async logout() {
    const response = await this.client.post('/auth/logout')
    return response.data
  }

  async getProfile() {
    const response = await this.client.get('/auth/me')
    return response.data
  }

  async getPendingRegistrations(): Promise<PendingRegistration[]> {
    const response = await this.client.get<{ registrations: PendingRegistration[] }>(
      '/admin/registrations/pending'
    )
    return response.data.registrations
  }

  async approveRegistration(userId: number): Promise<{ message: string }> {
    const response = await this.client.post<{ message: string }>(
      `/admin/registrations/${userId}/approve`
    )
    return response.data
  }

  // Reports
  async getReports(params?: Record<string, unknown>) {
    const response = await this.client.get('/reports', { params })
    return response.data
  }

  async getReportStats() {
    const response = await this.client.get('/reports/stats')
    return response.data
  }

  async getRecentReportActivity(limit = 5) {
    const response = await this.client.get('/reports/activity', { params: { limit } })
    return response.data
  }

  async getReport(id: number) {
    const response = await this.client.get(`/reports/${id}`)
    return response.data
  }

  async createReport(data: FormData) {
    const response = await this.client.post('/reports', data, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return response.data
  }

  async updateReport(id: number, data: Record<string, unknown>) {
    const response = await this.client.patch(`/reports/${id}`, data)
    return response.data
  }

  async deleteReport(id: number) {
    const response = await this.client.delete(`/reports/${id}`)
    return response.data
  }

  // Claims
  async getClaims(params?: Record<string, unknown>) {
    const response = await this.client.get('/claims', { params })
    return response.data
  }

  async createClaim(data: { report_id: number; claim_note?: string }) {
    const response = await this.client.post('/claims', data)
    return response.data
  }

  async updateClaim(id: number, data: { status: string; reviewer_note?: string }) {
    const response = await this.client.patch(`/claims/${id}`, data)
    return response.data
  }

  // Matching
  async getMatches(params?: Record<string, unknown>) {
    const response = await this.client.get('/matching', { params })
    return response.data
  }

  async runMatching(reportId?: number) {
    const url = reportId !== undefined ? `/matching/run/${reportId}` : '/matching/run'
    const response = await this.client.post(url)
    return response.data
  }

  // Categories
  async getCategories() {
    const response = await this.client.get('/categories')
    return response.data
  }

  // Locations
  async getLocations() {
    const response = await this.client.get('/locations')
    return response.data
  }

  // Buildings
  async getBuildings() {
    const response = await this.client.get('/buildings')
    return response.data
  }

  // Profile
  async updateProfile(data: { display_name?: string; phone?: string }) {
    const response = await this.client.patch('/auth/profile', data)
    return response.data
  }

  async updatePassword(data: { current_password: string; new_password: string }) {
    const response = await this.client.patch('/auth/password', data)
    return response.data
  }

  // Health
  async healthCheck() {
    const response = await this.client.get('/health')
    return response.data
  }
}

export const api = new ApiClient()