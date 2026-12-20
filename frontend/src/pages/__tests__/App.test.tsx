/* eslint-disable @typescript-eslint/no-explicit-any */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter, Outlet } from 'react-router-dom'
import { App } from '@/App'
import * as authStore from '@/store/authStore'
import { User } from '@/store/authStore'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

vi.mock('@/store/authStore', () => ({
  useAuthStore: vi.fn(),
}))

vi.mock('@/components/Layout', () => ({
  Layout: () => <div data-testid="layout">Layout<Outlet /></div>,
}))

vi.mock('@/pages/Dashboard', () => ({
  Dashboard: () => <div>Dashboard Page</div>,
}))

vi.mock('@/pages/Login', () => ({
  Login: () => <div>Login Page</div>,
}))

vi.mock('@/pages/Register', () => ({
  Register: () => <div>Register Page</div>,
}))

vi.mock('@/pages/Settings', () => ({
  Settings: () => <div>Settings Page</div>,
}))

vi.mock('@/pages/PendingRegistrations', () => ({
  PendingRegistrations: () => <div>Pending Registrations Page</div>,
}))

vi.mock('@/components/RequireRole', () => ({
  RequireRole: ({ children, fallback }: { children: React.ReactNode; fallback?: React.ReactNode }) => {
    const { user } = authStore.useAuthStore() as { user: User | null }
    const allowedRoles = ['ADMIN', 'SUPERADMIN']
    if (!user || !allowedRoles.includes(user.role)) {
      return fallback || <div>Access Denied</div>
    }
    return <>{children}</>
  },
}))

const mockStudentUser: User = {
  id: 1,
  email: 'student@test.com',
  display_name: 'Test Student',
  role: 'STUDENT',
  is_active: true,
  created_at: '2024-01-01T00:00:00Z',
  updated_at: '2024-01-01T00:00:00Z',
}

const mockAdminUser: User = {
  id: 2,
  email: 'admin@test.com',
  display_name: 'Test Admin',
  role: 'ADMIN',
  is_active: true,
  created_at: '2024-01-01T00:00:00Z',
  updated_at: '2024-01-01T00:00:00Z',
}

const renderApp = (user: User | null, isAuthenticated: boolean = false) => {
  ;(authStore.useAuthStore as any).mockReturnValue({
    user,
    csrfToken: user ? 'test-csrf' : null,
    isAuthenticated,
    isLoading: false,
  })

  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false, gcTime: 0 },
    },
  })

  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={['/admin/registrations']}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>
  )
}

describe('App Routes', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('redirects STUDENT from /admin/registrations to /dashboard', () => {
    renderApp(mockStudentUser, true)

    expect(screen.getByText('Dashboard Page')).toBeInTheDocument()
  })

  it('shows Pending Registrations for ADMIN user', () => {
    renderApp(mockAdminUser, true)

    expect(screen.getByText('Pending Registrations Page')).toBeInTheDocument()
  })

  it('shows Settings page when admin user navigates there', () => {
    ;(authStore.useAuthStore as any).mockReturnValue({
      user: mockAdminUser,
      csrfToken: 'test-csrf',
      isAuthenticated: true,
      isLoading: false,
    })

    const queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false, gcTime: 0 },
      },
    })

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter initialEntries={['/settings']}>
          <App />
        </MemoryRouter>
      </QueryClientProvider>
    )

    expect(screen.getByText('Settings Page')).toBeInTheDocument()
  })

  it('shows Settings page for SUPERADMIN role', () => {
    const superAdminUser: User = { ...mockStudentUser, role: 'SUPERADMIN' }
    ;(authStore.useAuthStore as any).mockReturnValue({
      user: superAdminUser,
      csrfToken: 'test-csrf',
      isAuthenticated: true,
      isLoading: false,
    })

    const queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false, gcTime: 0 },
      },
    })

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter initialEntries={['/settings']}>
          <App />
        </MemoryRouter>
      </QueryClientProvider>
    )

    expect(screen.getByText('Settings Page')).toBeInTheDocument()
  })

  it('denies STUDENT from Settings page', () => {
    ;(authStore.useAuthStore as any).mockReturnValue({
      user: mockStudentUser,
      csrfToken: 'test-csrf',
      isAuthenticated: true,
      isLoading: false,
    })

    const queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false, gcTime: 0 },
      },
    })

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter initialEntries={['/settings']}>
          <App />
        </MemoryRouter>
      </QueryClientProvider>
    )

    expect(screen.queryByText('Settings Page')).not.toBeInTheDocument()
  })

  it('redirects unauthenticated users to login', () => {
    ;(authStore.useAuthStore as any).mockReturnValue({
      user: null,
      csrfToken: null,
      isAuthenticated: false,
      isLoading: false,
    })

    const queryClient = new QueryClient({
      defaultOptions: {
        queries: { retry: false, gcTime: 0 },
      },
    })

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter initialEntries={['/dashboard']}>
          <App />
        </MemoryRouter>
      </QueryClientProvider>
    )

    expect(screen.getByText('Login Page')).toBeInTheDocument()
  })
})