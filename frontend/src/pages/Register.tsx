import { useState, useEffect } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Eye, EyeOff, Loader2 } from 'lucide-react'
import { api } from '@/services/api'
import { useAuthStore } from '@/store/authStore'

type Step = 'student' | 'otp' | 'password'

// Matches backend validate_usn: VTU (4KM23AI008), KTU (21AL123ABC), or Karnataka TUEK (AL12A12B123)
const USN_REGEX = /^(?:[1-9][A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{3}|[0-9]{2}[A-Z]{2}[0-9]{3}[A-Z]{2,3}|[A-Z]{2}[0-9]{2}[A-Z][0-9]{2}[A-Z][0-9]{3})$/

const usnSchema = z.object({
  usn: z.string()
    .trim()
    .toUpperCase()
    .min(1, 'USN is required')
    .regex(USN_REGEX, 'USN format is invalid'),
  email: z.string().email('Invalid email address'),
  displayName: z.string().min(1, 'Display name is required'),
})

type UsnForm = z.infer<typeof usnSchema>

const otpSchema = z.object({
  otp: z.string().length(6, 'OTP must be 6 digits'),
})

type OtpForm = z.infer<typeof otpSchema>

const passwordSchema = z.object({
  password: z.string().min(8, 'Password must be at least 8 characters'),
  confirmPassword: z.string(),
}).refine((data) => data.password === data.confirmPassword, {
  message: 'Passwords do not match',
  path: ['confirmPassword'],
})

type PasswordForm = z.infer<typeof passwordSchema>

export function Register() {
  const navigate = useNavigate()
  const { setAuth } = useAuthStore()
  const [step, setStep] = useState<Step>('student')
  const [error, setError] = useState('')
  const [usnData, setUsnData] = useState<{
    usn: string
    name: string
    department: string
  } | null>(null)
  const [email, setEmail] = useState('')
  const [displayName, setDisplayName] = useState('')
  const [otpToken, setOtpToken] = useState<number | null>(null)
  const [otpTimer, setOtpTimer] = useState(0)
  const [resendCooldown, setResendCooldown] = useState(false)
  const [showPassword, setShowPassword] = useState(false)

  const usnForm = useForm<UsnForm>({
    resolver: zodResolver(usnSchema),
  })

  const otpForm = useForm<OtpForm>({
    resolver: zodResolver(otpSchema),
  })

  const passwordForm = useForm<PasswordForm>({
    resolver: zodResolver(passwordSchema),
    defaultValues: {
      password: '',
      confirmPassword: '',
    },
  })

  useEffect(() => {
    if (email) {
      usnForm.setValue('email', email)
    }
    if (displayName) {
      usnForm.setValue('displayName', displayName)
    }
  }, [email, displayName, usnForm])

  useEffect(() => {
    let timer: ReturnType<typeof setTimeout> | null = null
    if (resendCooldown && otpTimer > 0) {
      timer = setTimeout(() => setOtpTimer(otpTimer - 1), 1000)
    } else if (resendCooldown && otpTimer === 0) {
      setResendCooldown(false)
    }
    return () => {
      if (timer) clearTimeout(timer)
    }
  }, [resendCooldown, otpTimer])

  const handleUSNSubmit = async (data: UsnForm) => {
    setError('')
    setEmail(data.email)
    setDisplayName(data.displayName)
    try {
      const response = await api.validateUSN({
        usn: data.usn.trim().toUpperCase(),
      })
      setUsnData({
        usn: response.usn,
        name: response.name,
        department: response.department,
      })
      // Send OTP for verification step
      const otpResponse = await api.sendRegistrationOTP({
        usn: response.usn,
        email: data.email,
        display_name: data.displayName,
      })
      setOtpToken(otpResponse.otp_token)
      setOtpTimer(otpResponse.expires_in)
      setResendCooldown(true)
      setStep('otp')
    } catch (err: unknown) {
      const axiosError = err as { response?: { data?: { message?: string } } }
      setError(axiosError.response?.data?.message || 'USN validation failed. Please try again.')
      setStep('student')
    }
  }

  const handlePasswordSubmit = async (data: PasswordForm) => {
    if (!usnData || !otpToken) return

    setError('')
    try {
      const response = await api.completeRegistration({
        otp_token: otpToken,
        usn: usnData.usn,
        email,
        display_name: displayName,
        department: usnData.department,
        password: data.password,
        password_confirm: data.confirmPassword,
      })
      setAuth(response.user, response.csrf_token)
      navigate('/dashboard')
    } catch (err: unknown) {
      const axiosError = err as { response?: { data?: { message?: string } } }
      setError(axiosError.response?.data?.message || 'Account creation failed. Please try again.')
    }
  }

  const handleOTPSubmit = async (data: OtpForm) => {
    if (!usnData || otpToken === null) return

    setError('')
    try {
      const response = await api.verifyRegistrationOTP({
        otp_token: otpToken,
        otp_code: data.otp,
      })
      // Store email from response (in case it differs from form email)
      setEmail(response.email)
      setStep('password')
    } catch (err: unknown) {
      const axiosError = err as { response?: { data?: { message?: string } } }
      setError(axiosError.response?.data?.message || 'OTP verification failed. Please try again.')
    }
  }

  const handleResendOTP = async () => {
    if (!usnData || resendCooldown) return

    setError('')
    try {
      const response = await api.resendOTP({
        otp_token: otpToken ?? undefined,
        usn: usnData.usn,
      })
      setOtpToken(response.otp_token)
      setOtpTimer(120)
      setResendCooldown(true)
    } catch (err: unknown) {
      const axiosError = err as { response?: { data?: { message?: string } } }
      setError(axiosError.response?.data?.message || 'Failed to resend OTP. Please try again.')
    }
  }

  return (
    <div className="min-h-screen bg-obsidian flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="flex justify-center mb-8">
          <Link to="/login" className="flex items-center gap-2">
            <div className="w-12 h-12 rounded-xl bg-laser flex items-center justify-center">
              <span className="text-white font-bold text-2xl">N</span>
            </div>
            <span className="font-semibold text-chrome text-2xl">NEXA TRACE</span>
          </Link>
        </div>

        {/* Step Indicator */}
        <div className="flex justify-center mb-6">
          <div className="flex items-center gap-4">
            <div className={`flex items-center gap-2 ${step === 'student' ? 'text-laser' : 'text-chrome'}`}>
              <div className={`w-8 h-8 rounded-full flex items-center justify-center ${step === 'student' ? 'bg-laser' : 'bg-obsidian-lighter border border-chrome/30'}`}>
                1
              </div>
              <span className="text-sm">Verify Student</span>
            </div>
            <div className="w-12 h-px bg-chrome/30"></div>
            <div className={`flex items-center gap-2 ${step === 'otp' ? 'text-laser' : 'text-chrome'}`}>
              <div className={`w-8 h-8 rounded-full flex items-center justify-center ${step === 'otp' ? 'bg-laser' : 'bg-obsidian-lighter border border-chrome/30'}`}>
                2
              </div>
              <span className="text-sm">Verify OTP</span>
            </div>
            <div className="w-12 h-px bg-chrome/30"></div>
            <div className={`flex items-center gap-2 ${step === 'password' ? 'text-laser' : 'text-chrome'}`}>
              <div className={`w-8 h-8 rounded-full flex items-center justify-center ${step === 'password' ? 'bg-laser' : 'bg-obsidian-lighter border border-chrome/30'}`}>
                3
              </div>
              <span className="text-sm">Set Password</span>
            </div>
          </div>
        </div>

        {/* Card */}
        <div className="card animate-fade-in">
          <div className="p-6 lg:p-8">
            <h1 className="text-2xl font-bold text-chrome text-center mb-2">
              {step === 'student' && 'Student Registration'}
              {step === 'otp' && 'Verify Your Email'}
              {step === 'password' && 'Create Your Account'}
            </h1>
            <p className="text-chrome-dark text-center mb-6">
              {step === 'student' && 'Enter your USN and email to verify your account'}
              {step === 'otp' && 'Enter the 6-digit code sent to your email'}
              {step === 'password' && 'Set your password to complete registration'}
            </p>

            {error && (
              <div className="mb-6 p-3 rounded-lg bg-laser/10 border border-laser/30 text-laser text-sm">
                {error}
              </div>
            )}

            {step === 'student' && !usnData && (
              <form onSubmit={usnForm.handleSubmit(handleUSNSubmit)} className="space-y-5">
                <div>
                  <label htmlFor="usn" className="label">
                    College USN <span className="text-laser">*</span>
                  </label>
                  <input
                    id="usn"
                    type="text"
                    {...usnForm.register('usn')}
                    className="input"
                    placeholder="Enter your USN (e.g., 21AL123ABC)"
                    disabled={usnForm.formState.isSubmitting}
                  />
                  {usnForm.formState.errors.usn && (
                    <p className="mt-1.5 text-sm text-laser">{usnForm.formState.errors.usn.message}</p>
                  )}
                </div>

                <div>
                  <label htmlFor="displayName" className="label">
                    Display Name <span className="text-laser">*</span>
                  </label>
                  <input
                    id="displayName"
                    type="text"
                    {...usnForm.register('displayName')}
                    className="input"
                    placeholder="John Doe"
                    disabled={usnForm.formState.isSubmitting}
                  />
                  {usnForm.formState.errors.displayName && (
                    <p className="mt-1.5 text-sm text-laser">{usnForm.formState.errors.displayName.message}</p>
                  )}
                </div>

                <div>
                  <label htmlFor="email" className="label">
                    Email Address <span className="text-laser">*</span>
                  </label>
                  <input
                    id="email"
                    type="email"
                    {...usnForm.register('email')}
                    className="input"
                    placeholder="student@example.com"
                    disabled={usnForm.formState.isSubmitting}
                  />
                  {usnForm.formState.errors.email && (
                    <p className="mt-1.5 text-sm text-laser">{usnForm.formState.errors.email.message}</p>
                  )}
                </div>

                <button
                  type="submit"
                  className="btn-primary w-full py-3"
                  disabled={usnForm.formState.isSubmitting}
                >
                  {usnForm.formState.isSubmitting ? (
                    <>
                      <Loader2 className="w-5 h-5 animate-spin" />
                      Verifying...
                    </>
                  ) : (
                    'Continue'
                  )}
                </button>
              </form>
            )}

            {step === 'student' && (
              <div className="mt-6 text-center">
                <p className="text-chrome-dark text-sm">
                  Already have an account?{' '}
                  <Link to="/login" className="text-laser hover:text-laser-light font-medium">
                    Sign In
                  </Link>
                </p>
              </div>
            )}

            {step === 'password' && usnData && (
              <form onSubmit={passwordForm.handleSubmit(handlePasswordSubmit)} className="space-y-5">
                <div className="p-3 rounded-lg bg-obsidian-lighter border border-chrome/20 text-sm space-y-1">
                  <div className="flex justify-between">
                    <span className="text-chrome-dark">USN:</span>
                    <span className="text-chrome font-medium">{usnData.usn}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-chrome-dark">Name:</span>
                    <span className="text-chrome font-medium">{displayName || usnData.name}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-chrome-dark">Department:</span>
                    <span className="text-chrome font-medium" data-testid="verified-department">{usnData.department}</span>
                  </div>
                </div>

                <div>
                  <label htmlFor="password" className="label">
                    Password <span className="text-laser">*</span>
                  </label>
                  <div className="relative">
                    <input
                      id="password"
                      type={showPassword ? 'text' : 'password'}
                      {...passwordForm.register('password')}
                      className="input pr-12"
                      placeholder="••••••••"
                      disabled={passwordForm.formState.isSubmitting}
                    />
                    <button
                      type="button"
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-chrome-dark hover:text-chrome"
                      onClick={() => setShowPassword(!showPassword)}
                      disabled={passwordForm.formState.isSubmitting}
                    >
                      {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                    </button>
                  </div>
                  {passwordForm.formState.errors.password && (
                    <p className="mt-1.5 text-sm text-laser">{passwordForm.formState.errors.password.message}</p>
                  )}
                </div>

                <div>
                  <label htmlFor="confirmPassword" className="label">
                    Confirm Password <span className="text-laser">*</span>
                  </label>
                  <input
                    id="confirmPassword"
                    type={showPassword ? 'text' : 'password'}
                    {...passwordForm.register('confirmPassword')}
                    className="input"
                    placeholder="••••••••"
                    disabled={passwordForm.formState.isSubmitting}
                  />
                  {passwordForm.formState.errors.confirmPassword && (
                    <p className="mt-1.5 text-sm text-laser">{passwordForm.formState.errors.confirmPassword.message}</p>
                  )}
                </div>

                <button
                  type="submit"
                  className="btn-primary w-full py-3"
                  disabled={passwordForm.formState.isSubmitting}
                >
                  {passwordForm.formState.isSubmitting ? (
                    <>
                      <Loader2 className="w-5 h-5 animate-spin" />
                      Setting password...
                    </>
                  ) : (
                    'Continue'
                  )}
                </button>
              </form>
            )}

            {step === 'otp' && usnData && email && (
              <form onSubmit={otpForm.handleSubmit(handleOTPSubmit)} className="space-y-5">
                <div>
                  <label htmlFor="otp" className="label">
                    Verification Code <span className="text-laser">*</span>
                  </label>
                  <input
                    id="otp"
                    type="text"
                    maxLength={6}
                    {...otpForm.register('otp')}
                    className="input text-center text-2xl tracking-wider"
                    placeholder="000000"
                    disabled={otpForm.formState.isSubmitting}
                    onChange={(e) => {
                      const value = e.target.value.replace(/\D/g, '').slice(0, 6)
                      otpForm.setValue('otp', value)
                    }}
                  />
                  {otpForm.formState.errors.otp && (
                    <p className="mt-1.5 text-sm text-laser">{otpForm.formState.errors.otp.message}</p>
                  )}
                </div>

                <p className="text-center text-sm text-chrome-dark">
                  Enter the 6-digit code sent to {email}
                </p>

                {resendCooldown && (
                  <p className="text-center text-sm text-chrome-dark">
                    Resend available in {otpTimer}s
                  </p>
                )}

                <button
                  type="submit"
                  className="btn-primary w-full py-3"
                  disabled={otpForm.formState.isSubmitting}
                >
                  {otpForm.formState.isSubmitting ? (
                    <>
                      <Loader2 className="w-5 h-5 animate-spin" />
                      Verifying...
                    </>
                  ) : (
                    'Verify and Continue'
                  )}
                </button>

                <button
                  type="button"
                  onClick={handleResendOTP}
                  disabled={resendCooldown}
                  className="btn-ghost w-full py-2 text-sm"
                >
                  Resend OTP
                </button>
              </form>
            )}

            {step === 'password' && usnData && (
              <div className="mt-6">
                <button
                  type="button"
                  onClick={() => {
                    setUsnData(null)
                    setError('')
                    setStep('student')
                  }}
                  className="btn-ghost w-full py-2 text-sm"
                >
                  Back
                </button>
              </div>
            )}
          </div>
        </div>

        <p className="text-center text-chrome-dark text-xs mt-6">
          College Lost & Found Management System — Karavali Institute of Technology
        </p>
      </div>
    </div>
  )
}