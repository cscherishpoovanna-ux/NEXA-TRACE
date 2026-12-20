/* eslint-disable @typescript-eslint/no-explicit-any */
import { describe, it, expect, vi, beforeEach } from 'vitest'

vi.mock('@/store/authStore', () => ({
  useAuthStore: {
    getState: () => ({ csrfToken: 'test-csrf-token', clearAuth: vi.fn() }),
  },
}))

vi.mock('axios', () => {
  const mockFn = vi.fn().mockResolvedValue({ data: {} })
  const instance = {
    post: mockFn,
    get: mockFn,
    patch: mockFn,
    delete: mockFn,
    interceptors: {
      request: { use: vi.fn() },
      response: { use: vi.fn() },
    },
  }

  const axios = {
    create: vi.fn(() => instance),
  }

  return {
    __esModule: true,
    default: axios,
  }
})

import { api, getApiErrorMessage } from '../api'
import axios from 'axios'

describe('ApiClient', () => {
  const mockedAxios = vi.mocked(axios)

  beforeEach(() => {
    vi.clearAllMocks()
    ;(mockedAxios.create as any).mockClear()
  })

  const mockInstance = () => mockedAxios.create() as any

  describe('Auth endpoints', () => {
    it('should call login endpoint with correct data', async () => {
      const mockResponse = { data: { message: 'Login successful', csrf_token: 'csrf-123', user: { id: 1, email: 'test@test.com', role: 'STUDENT' } } }
      mockInstance().post.mockResolvedValue(mockResponse)

      await api.login('test@test.com', 'password123')

      expect(mockInstance().post).toHaveBeenCalledWith('/auth/login', { email: 'test@test.com', password: 'password123' })
    })

    it('should call direct student registration with the required fields', async () => {
      const mockResponse = { data: { message: 'Account created', user: {} } }
      mockInstance().post.mockResolvedValue(mockResponse)

      await api.registerDirect({
        usn: '21AL123ABC',
        display_name: 'John Doe',
        email: 'test@test.com',
        password: 'Password123!',
        password_confirm: 'Password123!',
      })
      expect(mockInstance().post).toHaveBeenCalledWith('/auth/register', {
        usn: '21AL123ABC',
        display_name: 'John Doe',
        email: 'test@test.com',
        password: 'Password123!',
        password_confirm: 'Password123!',
      })
    })
  })

  describe('API error messages', () => {
    it('uses the response message or nested error message', () => {
      expect(getApiErrorMessage({ response: { data: { message: 'Invalid input' } } }, 'Fallback'))
        .toBe('Invalid input')
      expect(getApiErrorMessage({ response: { data: { error: { message: 'Conflict' } } } }, 'Fallback'))
        .toBe('Conflict')
    })

    it('uses status and network fallbacks', () => {
      expect(getApiErrorMessage({ response: { status: 429 } }, 'Fallback'))
        .toBe('Too many requests. Please try again later.')
      expect(getApiErrorMessage({ response: { status: 500 } }, 'Fallback'))
        .toBe('Server error. Please try again later.')
      expect(getApiErrorMessage(new Error('Network Error'), 'Network fallback'))
        .toBe('Network fallback')
    })
  })

  describe('Reports endpoints', () => {
    it('should call getReports endpoint', async () => {
      const mockResponse = { data: { reports: [] } }
      mockInstance().get.mockResolvedValue(mockResponse)

      const result = await api.getReports({ status: 'pending' })

      expect(result).toEqual({ reports: [] })
      expect(mockInstance().get).toHaveBeenCalledWith('/reports', { params: { status: 'pending' } })
    })

    it('should call createReport endpoint', async () => {
      const mockResponse = { data: { id: 1, title: 'Test Report' } }
      mockInstance().post.mockResolvedValue(mockResponse)

      const formData = new FormData()
      await api.createReport(formData)

      expect(mockInstance().post).toHaveBeenCalled()
    })
  })

  describe('Reference data endpoints', () => {
    it('normalizes category response shapes and excludes inactive categories', async () => {
      mockInstance().get.mockResolvedValue({
        data: {
          categories: [
            { id: 1, name: 'Books', slug: 'books' },
            { id: 2, name: 'Hidden', slug: 'hidden', is_active: false },
          ],
        },
      })

      const categories = await api.getCategories()

      expect(categories.map((category) => category.name)).toEqual(['Books'])
      expect(mockInstance().get).toHaveBeenCalledWith('/categories')
    })

    it('accepts locations without an associated building', async () => {
      mockInstance().get.mockResolvedValue({
        data: [{ id: 1, name: 'Open Courtyard', building: null }],
      })

      const locations = await api.getLocations()

      expect(locations).toEqual([{ id: 1, name: 'Open Courtyard', building: null }])
    })
  })

  describe('Claims endpoints', () => {
    it('should call getClaims endpoint', async () => {
      const mockResponse = { data: { claims: [] } }
      mockInstance().get.mockResolvedValue(mockResponse)

      const result = await api.getClaims({ status: 'pending' })

      expect(result).toEqual({ claims: [] })
      expect(mockInstance().get).toHaveBeenCalledWith('/claims', { params: { status: 'pending' } })
    })

    it('should call updateClaim endpoint', async () => {
      const mockResponse = { data: { id: 1, status: 'approved' } }
      mockInstance().patch.mockResolvedValue(mockResponse)

      await api.updateClaim(1, { status: 'approved' })

      expect(mockInstance().patch).toHaveBeenCalledWith('/claims/1', { status: 'approved' })
    })
  })
})
