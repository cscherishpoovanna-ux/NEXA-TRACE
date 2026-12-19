import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { Register } from '../Register'

const mockNavigate = vi.fn()
const { mockRegisterDirect, mockGetApiErrorMessage } = vi.hoisted(() => ({
  mockRegisterDirect: vi.fn(),
  mockGetApiErrorMessage: vi.fn((_err: unknown, fallback: string) => fallback),
}))

vi.mock('react-router-dom', async (importOriginal) => {
  const mod = await importOriginal<typeof import('react-router-dom')>()
  return {
    ...mod,
    useNavigate: () => mockNavigate,
    useLocation: () => ({ state: null }),
    Link: ({ children, ...props }: { children: React.ReactNode } & React.ComponentProps<'a'>) => <a {...props}>{children}</a>,
  }
})

vi.mock('@/services/api', () => ({
  api: {
    registerDirect: mockRegisterDirect,
  },
  getApiErrorMessage: mockGetApiErrorMessage,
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
    mockNavigate.mockClear()
  })

  describe('Initial Render', () => {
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

    it('should display the password input field', () => {
      renderRegister()
      expect(screen.getByLabelText('Password *')).toBeInTheDocument()
    })

    it('should display the confirm password input field', () => {
      renderRegister()
      expect(screen.getByLabelText('Confirm Password *')).toBeInTheDocument()
    })

    it('should display the Create Account button', () => {
      renderRegister()
      expect(screen.getByRole('button', { name: /Create Account/i })).toBeInTheDocument()
    })

    it('should display "Already have an account? Sign In" link', () => {
      renderRegister()
      expect(screen.getByText(/Already have an account/i)).toBeInTheDocument()
      expect(screen.getByText(/Sign In/i)).toBeInTheDocument()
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
      const submitButton = screen.getByRole('button', { name: /Create Account/i })
      fireEvent.click(submitButton)

      // Error should appear
      await waitFor(() => {
        expect(screen.getByText(/USN format is invalid/i)).toBeInTheDocument()
      })
    })

    it('should validate password on submit', async () => {
      renderRegister()

      const passwordInput = screen.getByLabelText('Password *')
      const confirmPasswordInput = screen.getByLabelText('Confirm Password *')

      // Fill weak password
      fireEvent.input(passwordInput, { target: { value: 'weak' } })
      fireEvent.input(confirmPasswordInput, { target: { value: 'weak' } })

      // Submit form - validation should prevent submission
      const submitButton = screen.getByRole('button', { name: /Create Account/i })
      fireEvent.click(submitButton)

      // Error should appear
      await waitFor(() => {
        expect(screen.getByText(/Password must be at least 8 characters/i)).toBeInTheDocument()
      })
    })

    it('should validate password confirmation match', async () => {
      renderRegister()

      const passwordInput = screen.getByLabelText('Password *')
      const confirmPasswordInput = screen.getByLabelText('Confirm Password *')

      // Fill password with confirm mismatch
      fireEvent.input(passwordInput, { target: { value: 'ValidPass1!' } })
      fireEvent.input(confirmPasswordInput, { target: { value: 'DifferentPass1!' } })

      // Submit form - validation should prevent submission
      const submitButton = screen.getByRole('button', { name: /Create Account/i })
      fireEvent.click(submitButton)

      // Error should appear
      await waitFor(() => {
        expect(screen.getByText(/Passwords do not match/i)).toBeInTheDocument()
      })
    })

    describe('Registration request', () => {
      const fillValidForm = () => {
        fireEvent.input(screen.getByLabelText(/College USN/i), { target: { value: '4KM23AI100' } })
        fireEvent.input(screen.getByLabelText(/Display Name/i), { target: { value: 'Test Student' } })
        fireEvent.input(screen.getByLabelText(/Email Address/i), { target: { value: 'student@kit.edu.in' } })
        fireEvent.input(screen.getByLabelText('Password *'), { target: { value: 'Password123!' } })
        fireEvent.input(screen.getByLabelText('Confirm Password *'), { target: { value: 'Password123!' } })
      }

      it('posts the direct registration fields and navigates to sign-in without setting auth', async () => {
        mockRegisterDirect.mockResolvedValue({ message: 'Account created' })
        renderRegister()
        fillValidForm()

        fireEvent.click(screen.getByRole('button', { name: /Create Account/i }))

        await waitFor(() => {
          expect(mockRegisterDirect).toHaveBeenCalledWith({
            usn: '4KM23AI100',
            display_name: 'Test Student',
            email: 'student@kit.edu.in',
            password: 'Password123!',
            password_confirm: 'Password123!',
          })
        })
        expect(mockNavigate).toHaveBeenCalledWith('/login', { state: { justRegistered: true } })
      })

      it('shows a submission error and keeps the inputs available', async () => {
        mockRegisterDirect.mockRejectedValue(new Error('Registration failed'))
        mockGetApiErrorMessage.mockReturnValueOnce('Email already registered')
        renderRegister()
        fillValidForm()

        fireEvent.click(screen.getByRole('button', { name: /Create Account/i }))

        expect(await screen.findByRole('alert')).toHaveTextContent('Email already registered')
        expect(screen.getByLabelText(/College USN/i)).toBeInTheDocument()
        expect(screen.getByLabelText(/Email Address/i)).toBeInTheDocument()
        expect(mockNavigate).not.toHaveBeenCalled()
      })
    })
  })
})