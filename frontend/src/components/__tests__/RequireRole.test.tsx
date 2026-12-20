/* eslint-disable @typescript-eslint/no-explicit-any */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { RequireRole } from '../RequireRole'
import * as authStore from '@/store/authStore'
import { User } from '@/store/authStore'

vi.mock('@/store/authStore', () => ({
  useAuthStore: vi.fn(),
}))

const mockUser: User = {
  id: 1,
  email: 'admin@test.com',
  display_name: 'Test Admin',
  role: 'STUDENT',
  is_active: true,
  created_at: '2024-01-01T00:00:00Z',
  updated_at: '2024-01-01T00:00:00Z',
}

describe('RequireRole', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders children when user has required role', () => {
    ;(authStore.useAuthStore as any).mockReturnValue({
      user: { ...mockUser, role: 'ADMIN' },
      csrfToken: 'test-csrf',
      isAuthenticated: true,
      isLoading: false,
    })

    render(
      <RequireRole allowedRoles={['ADMIN']}>
        <div>Admin Content</div>
      </RequireRole>
    )

    expect(screen.getByText('Admin Content')).toBeInTheDocument()
  })

  it('renders fallback when user lacks required role', () => {
    ;(authStore.useAuthStore as any).mockReturnValue({
      user: mockUser,
      csrfToken: 'test-csrf',
      isAuthenticated: true,
      isLoading: false,
    })

    render(
      <RequireRole allowedRoles={['ADMIN']} fallback={<div>Access Denied</div>}>
        <div>Admin Content</div>
      </RequireRole>
    )

    expect(screen.getByText('Access Denied')).toBeInTheDocument()
    expect(screen.queryByText('Admin Content')).not.toBeInTheDocument()
  })

  it('renders fallback when no user is logged in', () => {
    ;(authStore.useAuthStore as any).mockReturnValue({
      user: null,
      csrfToken: null,
      isAuthenticated: false,
      isLoading: false,
    })

    render(
      <RequireRole allowedRoles={['ADMIN']} fallback={<div>Login Required</div>}>
        <div>Admin Content</div>
      </RequireRole>
    )

    expect(screen.getByText('Login Required')).toBeInTheDocument()
    expect(screen.queryByText('Admin Content')).not.toBeInTheDocument()
  })

  it('renders children when no roles specified (permissive)', () => {
    ;(authStore.useAuthStore as any).mockReturnValue({
      user: mockUser,
      csrfToken: 'test-csrf',
      isAuthenticated: true,
      isLoading: false,
    })

    render(
      <RequireRole>
        <div>Everyone Can See This</div>
      </RequireRole>
    )

    expect(screen.getByText('Everyone Can See This')).toBeInTheDocument()
  })

  it('allows SUPERADMIN when ADMIN is required', () => {
    ;(authStore.useAuthStore as any).mockReturnValue({
      user: { ...mockUser, role: 'SUPERADMIN' },
      csrfToken: 'test-csrf',
      isAuthenticated: true,
      isLoading: false,
    })

    render(
      <RequireRole allowedRoles={['ADMIN', 'SUPERADMIN']}>
        <div>Content</div>
      </RequireRole>
    )

    expect(screen.getByText('Content')).toBeInTheDocument()
  })

  it('handles MODERATOR role correctly', () => {
    ;(authStore.useAuthStore as any).mockReturnValue({
      user: { ...mockUser, role: 'MODERATOR' },
      csrfToken: 'test-csrf',
      isAuthenticated: true,
      isLoading: false,
    })

    render(
      <RequireRole allowedRoles={['MODERATOR']}>
        <div>Moderator Dashboard</div>
      </RequireRole>
    )

    expect(screen.getByText('Moderator Dashboard')).toBeInTheDocument()
  })

  it('renders fallback when multiple roles specified and user has different role', () => {
    ;(authStore.useAuthStore as any).mockReturnValue({
      user: { ...mockUser, role: 'STUDENT' },
      csrfToken: 'test-csrf',
      isAuthenticated: true,
      isLoading: false,
    })

    render(
      <RequireRole allowedRoles={['ADMIN', 'MODERATOR']} fallback={<div>Not Authorized</div>}>
        <div>Admin/Moderator Only</div>
      </RequireRole>
    )

    expect(screen.getByText('Not Authorized')).toBeInTheDocument()
  })
})