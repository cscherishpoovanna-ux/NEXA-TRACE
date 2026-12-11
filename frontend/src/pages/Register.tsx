import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Eye, EyeOff, Loader2 } from 'lucide-react'
import { api } from '@/services/api'

const registerSchema = z.object({
  display_name: z.string().min(2, 'Display name must be at least 2 characters'),
  email: z.string().email('Invalid email address'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
  confirmPassword: z.string(),
  usn: z.string().optional(),
  department: z.string().optional(),
  phone: z.string().optional(),
}).refine((data) => data.password === data.confirmPassword, {
  message: 'Passwords do not match',
  path: ['confirmPassword'],
})

type RegisterForm = z.infer<typeof registerSchema>

export function Register() {
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [submitted, setSubmitted] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterForm>({
    resolver: zodResolver(registerSchema),
  })

  const onSubmit = async (data: RegisterForm) => {
    setIsSubmitting(true)
    setError('')

    try {
      await api.register({
        email: data.email,
        password: data.password,
        display_name: data.display_name,
        role: 'STUDENT',
      })
      setSubmitted(true)
    } catch (err: unknown) {
      const axiosError = err as { response?: { data?: { message?: string } } }
      setError(axiosError.response?.data?.message || 'Registration failed. Please try again.')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-obsidian flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="flex justify-center mb-8">
          <Link to="/register" className="flex items-center gap-2">
            <div className="w-12 h-12 rounded-xl bg-laser flex items-center justify-center">
              <span className="text-white font-bold text-2xl">N</span>
            </div>
            <span className="font-semibold text-chrome text-2xl">NEXA TRACE</span>
          </Link>
        </div>

        {/* Card */}
        <div className="card animate-fade-in">
          <div className="p-6 lg:p-8">
            <h1 className="text-2xl font-bold text-chrome text-center mb-2">Create Account</h1>
            <p className="text-chrome-dark text-center mb-6">Join NEXA TRACE to report and find lost items</p>

            {error && (
              <div className="mb-6 p-3 rounded-lg bg-laser/10 border border-laser/30 text-laser text-sm">
                {error}
              </div>
            )}

            {submitted ? (
              <div role="status" className="space-y-4">
                <p className="p-4 rounded-lg bg-green-500/10 border border-green-500/30 text-green-400">
                  Registration submitted. An administrator must approve your account before you can sign in.
                </p>
                <Link to="/login" className="btn-primary w-full py-3 justify-center">
                  Return to Sign In
                </Link>
              </div>
            ) : (
              <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
              <div>
                <label htmlFor="display_name" className="label">
                  Display Name
                </label>
                <input
                  id="display_name"
                  type="text"
                  autoComplete="name"
                  {...register('display_name')}
                  className="input"
                  placeholder="John Doe"
                  disabled={isSubmitting}
                />
                {errors.display_name && (
                  <p className="mt-1.5 text-sm text-laser">{errors.display_name.message}</p>
                )}
              </div>

              <div>
                <label htmlFor="email" className="label">
                  Email Address
                </label>
                <input
                  id="email"
                  type="email"
                  autoComplete="email"
                  {...register('email')}
                  className="input"
                  placeholder="student@kit.edu.in"
                  disabled={isSubmitting}
                />
                {errors.email && (
                  <p className="mt-1.5 text-sm text-laser">{errors.email.message}</p>
                )}
              </div>

              <div>
                <label htmlFor="password" className="label">
                  Password
                </label>
                <div className="relative">
                  <input
                    id="password"
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="new-password"
                    {...register('password')}
                    className="input pr-12"
                    placeholder="••••••••"
                    disabled={isSubmitting}
                  />
                  <button
                    type="button"
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-chrome-dark hover:text-chrome"
                    onClick={() => setShowPassword(!showPassword)}
                    disabled={isSubmitting}
                  >
                    {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                  </button>
                </div>
                {errors.password && (
                  <p className="mt-1.5 text-sm text-laser">{errors.password.message}</p>
                )}
              </div>

              <div>
                <label htmlFor="confirmPassword" className="label">
                  Confirm Password
                </label>
                <input
                  id="confirmPassword"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="new-password"
                  {...register('confirmPassword')}
                  className="input"
                  placeholder="••••••••"
                  disabled={isSubmitting}
                />
                {errors.confirmPassword && (
                  <p className="mt-1.5 text-sm text-laser">{errors.confirmPassword.message}</p>
                )}
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label htmlFor="usn" className="label">
                    USN (Optional)
                  </label>
                  <input
                    id="usn"
                    type="text"
                    {...register('usn')}
                    className="input"
                    placeholder="1KI21CS001"
                    disabled={isSubmitting}
                  />
                </div>
                <div>
                  <label htmlFor="department" className="label">
                    Department (Optional)
                  </label>
                  <input
                    id="department"
                    type="text"
                    {...register('department')}
                    className="input"
                    placeholder="Computer Science"
                    disabled={isSubmitting}
                  />
                </div>
              </div>

              <div>
                <label htmlFor="phone" className="label">
                  Phone (Optional)
                </label>
                <input
                  id="phone"
                  type="tel"
                  {...register('phone')}
                  className="input"
                  placeholder="+91 98765 43210"
                  disabled={isSubmitting}
                />
              </div>

              <button
                type="submit"
                className="btn-primary w-full py-3"
                disabled={isSubmitting}
              >
                {isSubmitting ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    Creating Account...
                  </>
                ) : (
                  'Create Account'
                )}
              </button>
              </form>
            )}

            {!submitted && (
              <div className="mt-6 text-center">
                <p className="text-chrome-dark text-sm">
                  Already have an account?{' '}
                  <Link to="/login" className="text-laser hover:text-laser-light font-medium">
                    Sign In
                  </Link>
                </p>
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