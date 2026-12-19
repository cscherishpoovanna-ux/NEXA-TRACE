import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Eye, EyeOff, Loader2 } from 'lucide-react'
import { api, getApiErrorMessage } from '@/services/api'

// Matches backend validate_usn: VTU (4KM23AI008), KTU (21AL123ABC), or Karnataka TUEK (AL12A12B123)
const USN_REGEX = /^(?:[1-9][A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{3}|[0-9]{2}[A-Z]{2}[0-9]{3}[A-Z]{2,3}|[A-Z]{2}[0-9]{2}[A-Z][0-9]{2}[A-Z][0-9]{3})$/

const registrationSchema = z.object({
  usn: z.string()
    .trim()
    .toUpperCase()
    .min(1, 'USN is required')
    .regex(USN_REGEX, 'USN format is invalid'),
  email: z.string().email('Invalid email address'),
  displayName: z.string().min(1, 'Display name is required'),
  password: z.string()
    .min(8, 'Password must be at least 8 characters')
    .regex(/[A-Z]/, 'Password must contain at least one uppercase letter')
    .regex(/[a-z]/, 'Password must contain at least one lowercase letter')
    .regex(/[0-9]/, 'Password must contain at least one digit')
    .regex(/[^A-Za-z0-9]/, 'Password must contain at least one special character'),
  confirmPassword: z.string(),
}).refine((data) => data.password === data.confirmPassword, {
  message: 'Passwords do not match',
  path: ['confirmPassword'],
})

type RegistrationForm = z.infer<typeof registrationSchema>

export function Register() {
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)

  const form = useForm<RegistrationForm>({
    resolver: zodResolver(registrationSchema),
  })

  const onSubmit = async (data: RegistrationForm) => {
    setError('')

    try {
      await api.registerDirect({
        usn: data.usn.trim().toUpperCase(),
        email: data.email,
        display_name: data.displayName.trim(),
        password: data.password,
        password_confirm: data.confirmPassword,
      })

      navigate('/login', { state: { justRegistered: true } })
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, 'Registration failed. Please try again.'))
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

        {/* Card */}
        <div className="card animate-fade-in">
          <div className="p-6 lg:p-8">
            <h1 className="text-2xl font-bold text-chrome text-center mb-2">
              Student Registration
            </h1>
            <p className="text-chrome-dark text-center mb-6">
              Create your account with your college USN
            </p>

            {error && (
              <div role="alert" className="mb-6 p-3 rounded-lg bg-laser/10 border border-laser/30 text-laser text-sm">
                {error}
              </div>
            )}

            <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-5">
              <div>
                <label htmlFor="usn" className="label">
                  College USN <span className="text-laser">*</span>
                </label>
                <input
                  id="usn"
                  type="text"
                  {...form.register('usn')}
                  className="input"
                  placeholder="Enter your USN (e.g., 21AL123ABC)"
                  disabled={form.formState.isSubmitting}
                />
                {form.formState.errors.usn && (
                  <p className="mt-1.5 text-sm text-laser">{form.formState.errors.usn.message}</p>
                )}
              </div>

              <div>
                <label htmlFor="displayName" className="label">
                  Display Name <span className="text-laser">*</span>
                </label>
                <input
                  id="displayName"
                  type="text"
                  {...form.register('displayName')}
                  className="input"
                  placeholder="John Doe"
                  disabled={form.formState.isSubmitting}
                />
                {form.formState.errors.displayName && (
                  <p className="mt-1.5 text-sm text-laser">{form.formState.errors.displayName.message}</p>
                )}
              </div>

              <div>
                <label htmlFor="email" className="label">
                  Email Address <span className="text-laser">*</span>
                </label>
                <input
                  id="email"
                  type="email"
                  {...form.register('email')}
                  className="input"
                  placeholder="student@example.com"
                  disabled={form.formState.isSubmitting}
                />
                {form.formState.errors.email && (
                  <p className="mt-1.5 text-sm text-laser">{form.formState.errors.email.message}</p>
                )}
              </div>

              <div>
                <label htmlFor="password" className="label">
                  Password <span className="text-laser">*</span>
                </label>
                <div className="relative">
                  <input
                    id="password"
                    type={showPassword ? 'text' : 'password'}
                    {...form.register('password')}
                    className="input pr-12"
                    placeholder="••••••••"
                    disabled={form.formState.isSubmitting}
                  />
                  <button
                    type="button"
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-chrome-dark hover:text-chrome"
                    onClick={() => setShowPassword(!showPassword)}
                    disabled={form.formState.isSubmitting}
                  >
                    {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                  </button>
                </div>
                {form.formState.errors.password && (
                  <p className="mt-1.5 text-sm text-laser">{form.formState.errors.password.message}</p>
                )}
              </div>

              <div>
                <label htmlFor="confirmPassword" className="label">
                  Confirm Password <span className="text-laser">*</span>
                </label>
                <div className="relative">
                  <input
                    id="confirmPassword"
                    type={showConfirmPassword ? 'text' : 'password'}
                    {...form.register('confirmPassword')}
                    className="input pr-12"
                    placeholder="••••••••"
                    disabled={form.formState.isSubmitting}
                  />
                  <button
                    type="button"
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-chrome-dark hover:text-chrome"
                    onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                    disabled={form.formState.isSubmitting}
                  >
                    {showConfirmPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                  </button>
                </div>
                {form.formState.errors.confirmPassword && (
                  <p className="mt-1.5 text-sm text-laser">{form.formState.errors.confirmPassword.message}</p>
                )}
              </div>

              <button
                type="submit"
                className="btn-primary w-full py-3"
                disabled={form.formState.isSubmitting}
              >
                {form.formState.isSubmitting ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    Creating account...
                  </>
                ) : (
                  'Create Account'
                )}
              </button>
            </form>

            <div className="mt-6 text-center">
              <p className="text-chrome-dark text-sm">
                Already have an account?{' '}
                <Link to="/login" className="text-laser hover:text-laser-light font-medium">
                  Sign In
                </Link>
              </p>
            </div>
          </div>
        </div>

        <p className="text-center text-chrome-dark text-xs mt-6">
          College Lost & Found Management System — Karavali Institute of Technology
        </p>
      </div>
    </div>
  )
}