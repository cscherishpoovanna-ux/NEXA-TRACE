import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { Register } from '../Register'

const mockSetAuth = vi.fn()
const mockNavigate = vi.fn()

vi.mock('@/store/authStore', () => ({
  useAuthStore: () => ({
    setAuth: mockSetAuth,
    csrfToken: 'test-csrf-token',
    isAuthenticated: true,
    isLoading: false,
    clearAuth: vi.fn(),
    setLoading: vi.fn(),
    updateUser: vi.fn(),
    logout: vi.fn(),
  }),
}))

vi.mock('react-router-dom', async (importOriginal) => {
  const mod = await importOriginal<typeof import('react-router-dom')>()
  return {
    ...mod,
    useNavigate: () => mockNavigate,
    Link: ({ children, ...props }: { children: React.ReactNode } & React.ComponentProps<'a'>) => <a {...props}>{children}</a>,
  }
})

vi.mock('@/services/api', () => ({
  api: {
    validateUSN: vi.fn(),
    sendRegistrationOTP: vi.fn(),
    verifyRegistrationOTP: vi.fn(),
    completeRegistration: vi.fn(),
    resendOTP: vi.fn(),
  },
}))

const renderRegister = () => {
  return render(
    <MemoryRouter>
      <Register />
    </MemoryRouter>
  )
}

describe('Register Component', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockSetAuth.mockClear()
    mockNavigate.mockClear()
  })

  describe('Initial Render - Student Step', () => {
    it('should display the Student Registration heading', () => {
      renderRegister()
      expect(screen.getByText('Student Registration')).toBeInTheDocument()
    })

    it('should display the USN input field', () => {
      renderRegister()
      expect(screen.getByLabelText(/College USN/i)).toBeInTheDocument()
    })

    it('should display the email input field', () => {
      renderRegister()
      expect(screen.getByLabelText(/Email Address/i)).toBeInTheDocument()
    })

    it('should display the display name input field', () => {
      renderRegister()
      expect(screen.getByLabelText(/Display Name/i)).toBeInTheDocument()
    })

    it('should display the Continue button', () => {
      renderRegister()
      expect(screen.getByRole('button', { name: /Continue/i })).toBeInTheDocument()
    })

    it('should display "Already have an account? Sign In" link on student step', () => {
      renderRegister()
      expect(screen.getByText(/Already have an account/i)).toBeInTheDocument()
      expect(screen.getByText(/Sign In/i)).toBeInTheDocument()
    })

    it('should show correct step indicator (1/3)', () => {
      renderRegister()
      expect(screen.getByText('1')).toHaveClass('bg-laser')
      expect(screen.getByText('2')).toHaveClass('bg-obsidian-lighter')
      expect(screen.getByText('3')).toHaveClass('bg-obsidian-lighter')
    })

    it('should show Verify Student as active step label', () => {
      renderRegister()
      expect(screen.getByText('Verify Student')).toBeInTheDocument()
    })
  })

  describe('Form Validation', () => {
    it('should validate USN format on submit', async () => {
      renderRegister()

      const usnInput = screen.getByLabelText(/College USN/i)
      const emailInput = screen.getByLabelText(/Email Address/i)
      const displayNameInput = screen.getByLabelText(/Display Name/i)

      // Fill valid data first
      fireEvent.input(usnInput, { target: { value: 'INVALID123' } })
      fireEvent.input(emailInput, { target: { value: 'test@test.com' } })
      fireEvent.input(displayNameInput, { target: { value: 'Test User' } })

      // Submit form - validation should prevent submission
      const submitButton = screen.getByRole('button', { name: /Continue/i })
      fireEvent.click(submitButton)

      // Error should appear
      await waitFor(() => {
        expect(screen.getByText(/USN format is invalid/i)).toBeInTheDocument()
      })
    })
  })
})