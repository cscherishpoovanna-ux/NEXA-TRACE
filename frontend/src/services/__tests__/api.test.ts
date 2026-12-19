import { describe, it, expect, vi, beforeEach } from 'vitest'

vi.mock('@/store/authStore', () => ({
  useAuthStore: {
    getState: () => ({ csrfToken: 'test-csrf-token', clearAuth: vi.fn() }),
  },
}))

vi.mock('axios', () => {
  const mockFn = vi.fn().mockResolvedValue({ data: {} })

  const axios = {
    create: vi.fn(() => ({
      post: mockFn,
      get: mockFn,
      patch: mockFn,
      delete: mockFn,
      interceptors: {
        request: { use: vi.fn() },
        response: { use: vi.fn() },
      },
    })),
  }

  return {
    __esModule: true,
    default: axios,
  }
})

import { api } from '../api'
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

    it('should call validateUSN endpoint', async () => {
      const mockResponse = {
        data: {
          message: 'USN valid',
          usn: '21AL123ABC',
          name: 'John Doe',
          department: 'Computer Science',
          institution_name: 'Test University',
        },
      }
      mockInstance().post.mockResolvedValue(mockResponse)

      const result = await api.validateUSN({ usn: '21AL123ABC' })

      expect(result.usn).toBe('21AL123ABC')
      expect(mockInstance().post).toHaveBeenCalledWith('/auth/register/usn', { usn: '21AL123ABC' })
    })

    it('should call sendRegistrationOTP endpoint', async () => {
      const mockResponse = {
        data: {
          message: 'OTP sent',
          email: 'test@test.com',
          otp_token: 12345,
          expires_in: 300,
        },
      }
      mockInstance().post.mockResolvedValue(mockResponse)

      const result = await api.sendRegistrationOTP({
        usn: '21AL123ABC',
        email: 'test@test.com',
        display_name: 'John Doe',
      })

      expect(result.otp_token).toBe(12345)
      expect(mockInstance().post).toHaveBeenCalledWith('/auth/register/otp', {
        usn: '21AL123ABC',
        email: 'test@test.com',
        display_name: 'John Doe',
      })
    })

    it('should call verifyRegistrationOTP endpoint', async () => {
      const mockResponse = {
        data: {
          message: 'OTP verified',
          email: 'test@test.com',
          usn: '21AL123ABC',
          display_name: 'John Doe',
          department: 'Computer Science',
        },
      }
      mockInstance().post.mockResolvedValue(mockResponse)

      const result = await api.verifyRegistrationOTP({ otp_token: 12345, otp_code: '123456' })

      expect(result.email).toBe('test@test.com')
      expect(result.usn).toBe('21AL123ABC')
      expect(mockInstance().post).toHaveBeenCalledWith('/auth/register/verify', { otp_token: 12345, otp_code: '123456' })
    })

    it('should call completeRegistration endpoint', async () => {
      const mockResponse = {
        data: {
          message: 'Registration complete',
          user: {
            id: 1,
            email: 'test@test.com',
            display_name: 'John Doe',
            role: 'STUDENT',
            usn: '21AL123ABC',
            department: 'Computer Science',
            is_active: true,
            created_at: '2024-01-01T00:00:00Z',
            updated_at: '2024-01-01T00:00:00Z',
          },
          csrf_token: 'csrf-token-123',
          expires_in: 3600,
        },
      }
      mockInstance().post.mockResolvedValue(mockResponse)

      const result = await api.completeRegistration({
        otp_token: 12345,
        usn: '21AL123ABC',
        email: 'test@test.com',
        display_name: 'John Doe',
        department: 'Computer Science',
        password: 'password123',
        password_confirm: 'password123',
      })

      expect(result.user.usn).toBe('21AL123ABC')
      expect(result.csrf_token).toBe('csrf-token-123')
    })

    it('should call resendOTP endpoint', async () => {
      const mockResponse = {
        data: {
          message: 'OTP resent',
          email: 'test@test.com',
          otp_token: 67890,
          expires_in: 300,
        },
      }
      mockInstance().post.mockResolvedValue(mockResponse)

      const result = await api.resendOTP({ otp_token: 12345, usn: '21AL123ABC' })

      expect(result.otp_token).toBe(67890)
      expect(mockInstance().post).toHaveBeenCalledWith('/auth/register/otp/resend', { otp_token: 12345, usn: '21AL123ABC' })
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
