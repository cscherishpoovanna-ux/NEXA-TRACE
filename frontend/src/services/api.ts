import axios, { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from 'axios'
import { useAuthStore } from '@/store/authStore'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1'

export interface CategoryOption {
  id: number
  name: string
  slug: string
  icon?: string | null
  color?: string | null
  description?: string | null
  is_active?: boolean
}

export interface LocationOption {
  id: number
  name: string
  building: { id: number; name: string; code?: string | null } | null
  floor?: string | null
  color?: string | null
  is_active?: boolean
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

function getActiveReferenceList<T extends { is_active?: boolean }>(
  data: unknown,
  key: string
): T[] {
  const items = Array.isArray(data)
    ? data
    : isRecord(data) && Array.isArray(data[key])
      ? data[key]
      : undefined

  if (!items) {
    throw new Error(`Invalid ${key} response from the API`)
  }

  return items.filter(
    (item): item is T => isRecord(item) && (!('is_active' in item) || item.is_active !== false)
  )
}

export function getApiErrorMessage(err: unknown, fallback = 'An error occurred'): string {
  const isRecord = (value: unknown): value is Record<string, unknown> =>
    typeof value === 'object' && value !== null
  const error = isRecord(err) ? err : {}
  const response = isRecord(error.response) ? error.response : undefined
  const data = response && isRecord(response.data) ? response.data : undefined
  const message = (value: unknown): string | undefined =>
    typeof value === 'string' && value.trim() ? value : undefined

  const responseMessage = message(data?.message)
  if (responseMessage) return responseMessage
  const nestedMessage = isRecord(data?.error) ? message(data.error.message) : undefined
  if (nestedMessage) return nestedMessage
  if (response?.status === 429) return 'Too many requests. Please try again later.'
  if (response?.status === 500) return 'Server error. Please try again later.'
  return fallback
}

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

  async logout() {
    const response = await this.client.post('/auth/logout')
    return response.data
  }

  async getProfile() {
    const response = await this.client.get('/auth/me')
    return response.data
  }

  // Direct password-only student registration
  async registerDirect(data: {
    usn: string
    display_name: string
    email: string
    password: string
    password_confirm: string
  }): Promise<{
    message: string
    user: {
      id: number
      email: string
      display_name: string
      role: 'STUDENT' | 'STAFF' | 'MODERATOR' | 'ADMIN' | 'SUPERADMIN'
      usn: string
      department: string | null
      is_active: boolean
      registration_approved: boolean
      created_at: string
      updated_at: string
    }
  }> {
    const response = await this.client.post('/auth/register', data)
    return response.data
  }

  // Step 1 of OTP registration: send 6-digit OTP to email
  async sendRegistrationOTP(data: {
    usn: string
    display_name: string
    email: string
  }): Promise<{
    message: string
    email: string
    otp_token: string
    expires_in: number
    department?: string | null
  }> {
    const response = await this.client.post('/auth/register/otp', data)
    return response.data
  }

  // Step 2 of OTP registration: verify the OTP
  async verifyRegistrationOTP(data: {
    otp_token: string
    otp_code: string
  }): Promise<{
    message: string
    usn: string
    email: string
    display_name: string
    department?: string | null
  }> {
    const response = await this.client.post('/auth/register/verify', data)
    return response.data
  }

  // Step 3 of OTP registration: create account with password
  async completeRegistration(data: {
    otp_token: string
    email: string
    usn: string
    display_name: string
    password: string
    password_confirm: string
  }): Promise<{
    message: string
    user: {
      id: number
      email: string
      display_name: string
      role: 'STUDENT' | 'STAFF' | 'MODERATOR' | 'ADMIN' | 'SUPERADMIN'
      usn: string
      department: string | null
      is_active: boolean
      registration_approved: boolean
      created_at: string
      updated_at: string
    }
  }> {
    const response = await this.client.post('/auth/register/complete', data)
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

  async getAdminStats() {
    const response = await this.client.get('/admin/stats')
    return response.data
  }

  async getReport(id: number) {
    const response = await this.client.get(`/reports/${id}`)
    return response.data
  }

  async createReport(data: FormData) {
    // Don't pass Content-Type header for FormData - let axios auto-detect multipart boundary
    const response = await this.client.post('/reports', data)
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

  async getClaim(id: number) {
    const response = await this.client.get(`/claims/${id}`)
    return response.data
  }

  async createClaim(data: { report_id: number; claim_note?: string; ownership_verification_answer?: string }) {
    const response = await this.client.post('/claims', data)
    return response.data
  }

  async updateClaim(id: number, data: { status: string; reviewer_note?: string }) {
    const response = await this.client.patch(`/claims/${id}`, data)
    return response.data
  }

  // Matching
  async getMatches(params?: Record<string, unknown>) {
    const response = await this.client.get('/matches', { params })
    return response.data
  }

  async runMatching(reportId?: number) {
    const url = reportId !== undefined ? `/matching/run/${reportId}` : '/matching/run'
    const response = await this.client.post(url)
    return response.data
  }

  // Categories
  async getCategories(): Promise<CategoryOption[]> {
    const response = await this.client.get('/categories')
    return getActiveReferenceList<CategoryOption>(response.data, 'categories')
  }

  // Locations
  async getLocations(): Promise<LocationOption[]> {
    const response = await this.client.get('/locations')
    return getActiveReferenceList<LocationOption>(response.data, 'locations')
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

  async getNotificationsUnreadCount() {
    const response = await this.client.get(`/notifications/unread-count`)
    return response.data
  }

  async getNotifications(params?: Record<string, unknown>) {
    const response = await this.client.get(`/notifications`, { params })
    return response.data
  }

  async markNotificationRead(notificationId: number) {
    const response = await this.client.patch(`/notifications/${notificationId}/read`)
    return response.data
  }

  async markAllNotificationsRead() {
    const response = await this.client.post(`/notifications/read-all`)
    return response.data
  }

  async createHandover(claimId: number) {
    const response = await this.client.post(`/claims/${claimId}/handover`)
    return response.data
  }

  async confirmHandover(claimId: number, token: string) {
    const response = await this.client.post(`/claims/${claimId}/handover/confirm`, { token })
    return response.data
  }
}

export const api = new ApiClient()