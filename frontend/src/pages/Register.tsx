import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Eye, EyeOff, Loader2 } from 'lucide-react'
import { api, getApiErrorMessage } from '@/services/api'

const USN_REGEX = /^(?:[1-9][A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{3}|[0-9]{2}[A-Z]{2}[0-9]{3}[A-Z]{2,3}|[A-Z]{2}[0-9]{2}[A-Z][0-9]{2}[A-Z][0-9]{3})$/
const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

type Step = 'info' | 'otp' | 'password'

const STEPS: { id: Step; label: string }[] = [
  { id: 'info', label: 'Your details' },
  { id: 'otp', label: 'Verify email' },
  { id: 'password', label: 'Set password' },
]

function passwordProblem(pw: string): string | null {
  if (pw.length < 8) return 'Password must be at least 8 characters'
  if (!/[A-Z]/.test(pw)) return 'Password must contain at least one uppercase letter'
  if (!/[a-z]/.test(pw)) return 'Password must contain at least one lowercase letter'
  if (!/[0-9]/.test(pw)) return 'Password must contain at least one digit'
  if (!/[^A-Za-z0-9]/.test(pw)) return 'Password must contain at least one special character'
  return null
}

export function Register() {
  const navigate = useNavigate()
  const [step, setStep] = useState<Step>('info')
  const [usn, setUsn] = useState('')
  const [displayName, setDisplayName] = useState('')
  const [email, setEmail] = useState('')
  const [otpToken, setOtpToken] = useState('')
  const [otpCode, setOtpCode] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(false)
  const [cooldown, setCooldown] = useState(0)

  useEffect(() => {
    if (cooldown <= 0) return
    const timer = setTimeout(() => setCooldown((c) => c - 1), 1000)
    return () => clearTimeout(timer)
  }, [cooldown])

  const sendOtp = async () => {
    const response = await api.sendRegistrationOTP({
      usn: usn.trim().toUpperCase(),
      display_name: displayName.trim(),
      email: email.trim().toLowerCase(),
    })
    setOtpToken(response.otp_token)
    setOtpCode('')
    setCooldown(60)
  }

  const handleInfo = async (e: FormEvent) => {
    e.preventDefault()
    setError('')
    setNotice('')
    if (!USN_REGEX.test(usn.trim().toUpperCase())) return setError('USN format is invalid')
    if (displayName.trim().length < 2) return setError('Display name is required')
    if (!EMAIL_REGEX.test(email.trim())) return setError('Enter a valid email address')
    setLoading(true)
    try {
      await sendOtp()
      setNotice(`We sent a 6-digit code to ${email.trim().toLowerCase()}.`)
      setStep('otp')
    } catch (err) {
      setError(getApiErrorMessage(err, 'Could not send the verification code.'))
    } finally {
      setLoading(false)
    }
  }

  const handleResend = async () => {
    setError('')
    setNotice('')
    setLoading(true)
    try {
      await sendOtp()
      setNotice('A new code has been sent.')
    } catch (err) {
      setError(getApiErrorMessage(err, 'Could not resend the code.'))
    } finally {
      setLoading(false)
    }
  }

  const handleOtp = async (e: FormEvent) => {
    e.preventDefault()
    setError('')
    setNotice('')
    if (!/^\d{6}$/.test(otpCode)) return setError('Enter the 6-digit code')
    setLoading(true)
    try {
      await api.verifyRegistrationOTP({ otp_token: otpToken, otp_code: otpCode })
      setStep('password')
    } catch (err) {
      setError(getApiErrorMessage(err, 'Verification failed.'))
    } finally {
      setLoading(false)
    }
  }

  const handlePassword = async (e: FormEvent) => {
    e.preventDefault()
    setError('')
    const problem = passwordProblem(password)
    if (problem) return setError(problem)
    if (password !== confirmPassword) return setError('Passwords do not match')
    setLoading(true)
    try {
      await api.completeRegistration({
        otp_token: otpToken,
        email: email.trim().toLowerCase(),
        usn: usn.trim().toUpperCase(),
        display_name: displayName.trim(),
        password,
        password_confirm: confirmPassword,
      })
      navigate('/login', { state: { justRegistered: true } })
    } catch (err) {
      setError(getApiErrorMessage(err, 'Could not create the account.'))
    } finally {
      setLoading(false)
    }
  }

  const stepIndex = STEPS.findIndex((s) => s.id === step)

  return (
    <div className="min-h-screen bg-obsidian flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="card animate-fade-in">
          <div className="p-6 lg:p-8">
            <h1 className="text-2xl font-bold text-chrome text-center mb-2">Student Registration</h1>
            <p className="text-chrome-dark text-center mb-6">
              {step === 'info' && 'Enter your USN, name and email. We will send a verification code to your email.'}
              {step === 'otp' && `Enter the 6-digit code sent to ${email.trim().toLowerCase()}.`}
              {step === 'password' && 'Create a password to finish your account.'}
            </p>

            <ol className="flex items-center justify-between mb-6 text-xs" aria-label="Registration steps">
              {STEPS.map((s, i) => (
                <li
                  key={s.id}
                  aria-current={i === stepIndex ? 'step' : undefined}
                  className={i <= stepIndex ? 'text-laser font-medium' : 'text-chrome-dark'}
                >
                  {i + 1}. {s.label}
                </li>
              ))}
            </ol>

            {error && (
              <div role="alert" className="mb-6 p-3 rounded-lg bg-laser/10 border border-laser/30 text-laser text-sm">
                {error}
              </div>
            )}
            {notice && !error && (
              <div role="status" className="mb-6 p-3 rounded-lg bg-white/5 border border-white/10 text-chrome text-sm">
                {notice}
              </div>
            )}

            {step === 'info' && (
              <form onSubmit={handleInfo} noValidate className="space-y-5">
                <div>
                  <label htmlFor="usn" className="label">College USN <span className="text-laser">*</span></label>
                  <input id="usn" className="input" value={usn} onChange={(e) => setUsn(e.target.value)} placeholder="4KM23AI008" disabled={loading} autoComplete="off" />
                </div>
                <div>
                  <label htmlFor="displayName" className="label">Display Name <span className="text-laser">*</span></label>
                  <input id="displayName" className="input" value={displayName} onChange={(e) => setDisplayName(e.target.value)} placeholder="Your full name" disabled={loading} autoComplete="name" />
                </div>
                <div>
                  <label htmlFor="email" className="label">Email Address <span className="text-laser">*</span></label>
                  <input id="email" type="email" className="input" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@gmail.com" disabled={loading} autoComplete="email" />
                </div>
                <button type="submit" className="btn-primary w-full py-3 flex items-center justify-center gap-2" disabled={loading}>
                  {loading && <Loader2 className="w-4 h-4 animate-spin" />}
                  {loading ? 'Sending code...' : 'Continue'}
                </button>
              </form>
            )}

            {step === 'otp' && (
              <form onSubmit={handleOtp} noValidate className="space-y-5">
                <div>
                  <label htmlFor="otp" className="label">Verification code <span className="text-laser">*</span></label>
                  <input
                    id="otp"
                    className="input tracking-widest text-center text-lg"
                    inputMode="numeric"
                    maxLength={6}
                    autoComplete="one-time-code"
                    autoFocus
                    value={otpCode}
                    onChange={(e) => setOtpCode(e.target.value.replace(/\D/g, ''))}
                    placeholder="123456"
                    disabled={loading}
                  />
                </div>
                <button type="submit" className="btn-primary w-full py-3 flex items-center justify-center gap-2" disabled={loading}>
                  {loading && <Loader2 className="w-4 h-4 animate-spin" />}
                  {loading ? 'Verifying...' : 'Verify code'}
                </button>
                <div className="flex items-center justify-between text-sm">
                  <button type="button" className="text-laser hover:text-laser-light disabled:opacity-50" onClick={handleResend} disabled={loading || cooldown > 0}>
                    {cooldown > 0 ? `Resend code in ${cooldown}s` : 'Resend code'}
                  </button>
                  <button type="button" className="text-chrome-dark hover:text-chrome" onClick={() => { setStep('info'); setError(''); setNotice('') }} disabled={loading}>
                    Change email/USN
                  </button>
                </div>
              </form>
            )}

            {step === 'password' && (
              <form onSubmit={handlePassword} noValidate className="space-y-5">
                <div>
                  <label htmlFor="password" className="label">Password <span className="text-laser">*</span></label>
                  <div className="relative">
                    <input id="password" type={showPassword ? 'text' : 'password'} className="input pr-12" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" disabled={loading} />
                    <button type="button" aria-label={showPassword ? 'Hide password' : 'Show password'} className="absolute right-3 top-1/2 -translate-y-1/2 text-chrome-dark hover:text-chrome" onClick={() => setShowPassword((v) => !v)}>
                      {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                    </button>
                  </div>
                </div>
                <div>
                  <label htmlFor="confirmPassword" className="label">Confirm Password <span className="text-laser">*</span></label>
                  <input id="confirmPassword" type={showPassword ? 'text' : 'password'} className="input" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} autoComplete="new-password" disabled={loading} />
                </div>
                <p className="text-xs text-chrome-dark">At least 8 characters with an uppercase letter, a lowercase letter, a digit and a special character.</p>
                <button type="submit" className="btn-primary w-full py-3 flex items-center justify-center gap-2" disabled={loading}>
                  {loading && <Loader2 className="w-4 h-4 animate-spin" />}
                  {loading ? 'Creating account...' : 'Create account'}
                </button>
              </form>
            )}

            <div className="mt-6 text-center">
              <p className="text-chrome-dark text-sm">
                Already have an account?{' '}
                <Link to="/login" className="text-laser hover:text-laser-light font-medium">Sign In</Link>
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
