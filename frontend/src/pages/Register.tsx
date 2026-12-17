import { useState, useEffect } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Eye, EyeOff, Loader2, Shield } from 'lucide-react'
import { api } from '@/services/api'
import { useAuthStore } from '@/store/authStore'

type Step = 'usn' | 'password' | 'otp'

// Matches backend validate_usn: VTU (4KM23AI008), KTU (21AL123ABC), or Karnataka TUEK (AL12A12B123)
const USN_REGEX = /^(?:[1-9][A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{3}|[0-9]{2}[A-Z]{2}[0-9]{3}[A-Z]{2,3}|[A-Z]{2}[0-9]{2}[A-Z][0-9]{2}[A-Z][0-9]{3})$/

const usnSchema = z.object({
  usn: z.string()
    .trim()
    .toUpperCase()
    .min(1, 'USN is required')
    .regex(USN_REGEX, 'USN format is invalid. Expected format: 4KM23AI008'),
})

type UsnForm = z.infer<typeof usnSchema>

const passwordSchema = z.object({
  displayName: z.string().min(2, 'Display name must be at least 2 characters'),
  email: z.string().email('Invalid email address'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
  confirmPassword: z.string(),
}).refine((data) => data.password === data.confirmPassword, {
  message: 'Passwords do not match',
  path: ['confirmPassword'],
})

type PasswordForm = z.infer<typeof passwordSchema>

const otpSchema = z.object({
  otp: z.string().length(6, 'OTP must be 6 digits'),
})

type OtpForm = z.infer<typeof otpSchema>

export function Register() {
  const navigate = useNavigate()
  const { setAuth } = useAuthStore()
  const [step, setStep] = useState<Step>('usn')
  const [error, setError] = useState('')
  const [usnData, setUsnData] = useState<{
    usn: string
    name: string
    department: string
    email: string
  } | null>(null)
  const [otpToken, setOtpToken] = useState<number | null>(null)
  const [otpTimer, setOtpTimer] = useState(0)
  const [resendCooldown, setResendCooldown] = useState(false)
  const [showPassword, setShowPassword] = useState(false)

  const usnForm = useForm<UsnForm>({
    resolver: zodResolver(usnSchema),
  })

  const passwordForm = useForm<PasswordForm>({
    resolver: zodResolver(passwordSchema),
    defaultValues: {
      email: '',
      displayName: '',
      password: '',
      confirmPassword: '',
    },
  })

  const otpForm = useForm<OtpForm>({
    resolver: zodResolver(otpSchema),
  })

  useEffect(() => {
    if (usnData?.email) {
      passwordForm.setValue('email', usnData.email)
    }
  }, [usnData?.email, passwordForm])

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
    try {
      const response = await api.validateUSN({
        usn: data.usn.trim().toUpperCase(),
      })
      setUsnData({
        usn: response.usn,
        name: response.name,
        department: response.department,
        email: '',
      })
      passwordForm.setValue('displayName', response.name)
      setStep('password')
    } catch (err: unknown) {
      const axiosError = err as { response?: { data?: { message?: string } } }
      setError(axiosError.response?.data?.message || 'USN validation failed. Please try again.')
    }
  }

  const handlePasswordSubmit = async (data: PasswordForm) => {
    if (!usnData) return

    setError('')
    try {
      const response = await api.sendRegistrationOTP({
        usn: usnData.usn,
        display_name: data.displayName,
        email: data.email,
        password: data.password,
      })
      setOtpToken(response.otp_token)
      setUsnData(prev => prev ? { ...prev, email: response.email || data.email } : null)
      setStep('otp')
      setOtpTimer(120)
      setResendCooldown(true)
    } catch (err: unknown) {
      const axiosError = err as { response?: { data?: { message?: string } } }
      setError(axiosError.response?.data?.message || 'Failed to send OTP. Please try again.')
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
      setAuth(response.user, response.csrf_token)
      navigate('/dashboard')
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
            <div className={`flex items-center gap-2 ${step === 'usn' ? 'text-laser' : 'text-chrome'}`}>
              <div className={`w-8 h-8 rounded-full flex items-center justify-center ${step === 'usn' ? 'bg-laser' : 'bg-obsidian-lighter border border-chrome/30'}`}>
                <Shield className="w-4 h-4" />
              </div>
              <span className="text-sm">Verify USN</span>
            </div>
            <div className="w-12 h-px bg-chrome/30"></div>
            <div className={`flex items-center gap-2 ${step === 'password' || step === 'otp' ? 'text-laser' : 'text-chrome'}`}>
              <div className={`w-8 h-8 rounded-full flex items-center justify-center ${step === 'password' ? 'bg-laser' : 'bg-obsidian-lighter border border-chrome/30'}`}>
                2
              </div>
              <span className="text-sm">Create Account</span>
            </div>
            <div className="w-12 h-px bg-chrome/30"></div>
            <div className={`flex items-center gap-2 ${step === 'otp' ? 'text-laser' : 'text-chrome'}`}>
              <div className={`w-8 h-8 rounded-full flex items-center justify-center ${step === 'otp' ? 'bg-laser' : 'bg-obsidian-lighter border border-chrome/30'}`}>
                3
              </div>
              <span className="text-sm">Verify OTP</span>
            </div>
          </div>
        </div>

        {/* Card */}
        <div className="card animate-fade-in">
          <div className="p-6 lg:p-8">
            <h1 className="text-2xl font-bold text-chrome text-center mb-2">
              {step === 'usn' && 'Student Registration'}
              {step === 'password' && 'Create Your Account'}
              {step === 'otp' && 'Verify Your Email'}
            </h1>
            <p className="text-chrome-dark text-center mb-6">
              {step === 'usn' && 'Enter your college USN to get started'}
              {step === 'password' && 'Set your password and verify your email'}
              {step === 'otp' && 'Enter the 6-digit code sent to your email'}
            </p>

            {error && (
              <div className="mb-6 p-3 rounded-lg bg-laser/10 border border-laser/30 text-laser text-sm">
                {error}
              </div>
            )}

            {step === 'usn' && !usnData && (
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
                    placeholder="4KM23AI008"
                    disabled={usnForm.formState.isSubmitting}
                  />
                  {usnForm.formState.errors.usn && (
                    <p className="mt-1.5 text-sm text-laser">{usnForm.formState.errors.usn.message}</p>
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

            {step === 'password' && usnData && (
              <form onSubmit={passwordForm.handleSubmit(handlePasswordSubmit)} className="space-y-5">
                <div className="p-3 rounded-lg bg-obsidian-lighter border border-chrome/20 text-sm space-y-1">
                  <div className="flex justify-between">
                    <span className="text-chrome-dark">USN:</span>
                    <span className="text-chrome font-medium">{usnData.usn}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-chrome-dark">Verified Name:</span>
                    <span className="text-chrome font-medium">{usnData.name}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-chrome-dark">Department:</span>
                    <span className="text-chrome font-medium" data-testid="verified-department">{usnData.department}</span>
                  </div>
                </div>

                <div>
                  <label htmlFor="displayName" className="label">
                    Display Name <span className="text-laser">*</span>
                  </label>
                  <input
                    id="displayName"
                    type="text"
                    {...passwordForm.register('displayName')}
                    className="input"
                    placeholder="John Doe"
                    disabled={passwordForm.formState.isSubmitting}
                  />
                  {passwordForm.formState.errors.displayName && (
                    <p className="mt-1.5 text-sm text-laser">{passwordForm.formState.errors.displayName.message}</p>
                  )}
                </div>

                <div>
                  <label htmlFor="email" className="label">
                    Email Address (Gmail) <span className="text-laser">*</span>
                  </label>
                  <input
                    id="email"
                    type="email"
                    {...passwordForm.register('email')}
                    className="input"
                    placeholder="student@example.com"
                    disabled={passwordForm.formState.isSubmitting}
                  />
                  {passwordForm.formState.errors.email && (
                    <p className="mt-1.5 text-sm text-laser">{passwordForm.formState.errors.email.message}</p>
                  )}
                </div>

                <div>
                  <label htmlFor="password" className="label">
                    Password *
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
                    Confirm Password *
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
                      Sending OTP...
                    </>
                  ) : (
                    'Send Verification Code'
                  )}
                </button>
              </form>
            )}

            {step === 'otp' && usnData && (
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
                  Enter the 6-digit code sent to {usnData.email}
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

            {step === 'usn' && (
              <div className="mt-6 text-center">
                <p className="text-chrome-dark text-sm">
                  Already have an account?{' '}
                  <Link to="/login" className="text-laser hover:text-laser-light font-medium">
                    Sign In
                  </Link>
                </p>
              </div>
            )}

            {usnData && step === 'password' && (
              <div className="mt-6">
                <button
                  type="button"
                  onClick={() => {
                    setUsnData(null)
                    setError('')
                    setStep('usn')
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