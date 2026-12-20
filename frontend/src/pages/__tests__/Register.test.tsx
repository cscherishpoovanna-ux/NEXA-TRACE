import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { Register } from '../Register'

const mockNavigate = vi.fn()
const { mockSendRegistrationOTP, mockVerifyRegistrationOTP, mockCompleteRegistration } = vi.hoisted(() => ({
  mockSendRegistrationOTP: vi.fn(),
  mockVerifyRegistrationOTP: vi.fn(),
  mockCompleteRegistration: vi.fn(),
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
    sendRegistrationOTP: mockSendRegistrationOTP,
    verifyRegistrationOTP: mockVerifyRegistrationOTP,
    completeRegistration: mockCompleteRegistration,
  },
  getApiErrorMessage: (err: unknown, fallback: string) => (err as { message?: string })?.message || fallback,
}))

const renderRegister = () => {
  return render(
    <MemoryRouter>
      <Register />
    </MemoryRouter>
  )
}

describe('Register Component (3-step wizard)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockNavigate.mockClear()
  })

  it('renders USN, Display Name, and Email fields on step 1', () => {
    renderRegister()
    expect(screen.getByLabelText(/College USN/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/Display Name/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/Email Address/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Continue/i })).toBeInTheDocument()
  })

  it('validates USN format on submit', async () => {
    renderRegister()
    fireEvent.input(screen.getByLabelText(/College USN/i), { target: { value: 'INVALID' } })
    fireEvent.input(screen.getByLabelText(/Display Name/i), { target: { value: 'Test Student' } })
    fireEvent.input(screen.getByLabelText(/Email Address/i), { target: { value: 'student@example.com' } })

    fireEvent.click(screen.getByRole('button', { name: /Continue/i }))

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent('USN format is invalid')
    })
    expect(mockSendRegistrationOTP).not.toHaveBeenCalled()
  })

  it('calls sendRegistrationOTP on valid step 1 and moves to OTP step', async () => {
    mockSendRegistrationOTP.mockResolvedValue({ otp_token: 'token123' })
    renderRegister()

    fireEvent.input(screen.getByLabelText(/College USN/i), { target: { value: '4KM23AI100' } })
    fireEvent.input(screen.getByLabelText(/Display Name/i), { target: { value: 'Test Student' } })
    fireEvent.input(screen.getByLabelText(/Email Address/i), { target: { value: 'student@kit.edu.in' } })

    fireEvent.click(screen.getByRole('button', { name: /Continue/i }))

    await waitFor(() => {
      expect(mockSendRegistrationOTP).toHaveBeenCalledWith({
        usn: '4KM23AI100',
        display_name: 'Test Student',
        email: 'student@kit.edu.in',
      })
    })

    expect(await screen.findByLabelText(/Verification code/i)).toBeInTheDocument()
  })

  it('keeps form fields visible and shows error if sendRegistrationOTP fails', async () => {
    mockSendRegistrationOTP.mockRejectedValue({ message: 'Email already registered' })
    renderRegister()

    fireEvent.input(screen.getByLabelText(/College USN/i), { target: { value: '4KM23AI100' } })
    fireEvent.input(screen.getByLabelText(/Display Name/i), { target: { value: 'Test Student' } })
    fireEvent.input(screen.getByLabelText(/Email Address/i), { target: { value: 'student@kit.edu.in' } })

    fireEvent.click(screen.getByRole('button', { name: /Continue/i }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Email already registered')
    expect(screen.getByLabelText(/College USN/i)).toBeInTheDocument()
  })

  it('verifies OTP and proceeds to password step, then completes registration', async () => {
    mockSendRegistrationOTP.mockResolvedValue({ otp_token: 'token123' })
    mockVerifyRegistrationOTP.mockResolvedValue({ message: 'OTP verified' })
    mockCompleteRegistration.mockResolvedValue({ message: 'Account created' })

    renderRegister()

    // Step 1
    fireEvent.input(screen.getByLabelText(/College USN/i), { target: { value: '4KM23AI100' } })
    fireEvent.input(screen.getByLabelText(/Display Name/i), { target: { value: 'Test Student' } })
    fireEvent.input(screen.getByLabelText(/Email Address/i), { target: { value: 'student@kit.edu.in' } })
    fireEvent.click(screen.getByRole('button', { name: /Continue/i }))

    // Step 2 (OTP)
    const otpInput = await screen.findByLabelText(/Verification code/i)
    fireEvent.input(otpInput, { target: { value: '123456' } })
    fireEvent.click(screen.getByRole('button', { name: /Verify code/i }))

    await waitFor(() => {
      expect(mockVerifyRegistrationOTP).toHaveBeenCalledWith({
        otp_token: 'token123',
        otp_code: '123456',
      })
    })

    // Step 3 (Password) - first password input, use name attribute to distinguish
    const passwordInput = await screen.getByLabelText(/Password/i, { selector: 'input#password' })
    const confirmPasswordInput = screen.getByLabelText(/Confirm Password/i)

    fireEvent.input(passwordInput, { target: { value: 'Password123!' } })
    fireEvent.input(confirmPasswordInput, { target: { value: 'DifferentPass1!' } })
    fireEvent.click(screen.getByRole('button', { name: /Create account/i }))

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent('Passwords do not match')
    })
    expect(mockCompleteRegistration).not.toHaveBeenCalled()

    // Fix confirm password and submit
    fireEvent.input(confirmPasswordInput, { target: { value: 'Password123!' } })
    fireEvent.click(screen.getByRole('button', { name: /Create account/i }))

    await waitFor(() => {
      expect(mockCompleteRegistration).toHaveBeenCalledWith({
        otp_token: 'token123',
        email: 'student@kit.edu.in',
        usn: '4KM23AI100',
        display_name: 'Test Student',
        password: 'Password123!',
        password_confirm: 'Password123!',
      })
    })

    expect(mockNavigate).toHaveBeenCalledWith('/login', { state: { justRegistered: true } })
  })
})
