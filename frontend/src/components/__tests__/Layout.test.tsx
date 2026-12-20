/* eslint-disable @typescript-eslint/no-explicit-any */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { Layout } from '../Layout'
import * as authStore from '@/store/authStore'
import { User } from '@/store/authStore'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { api } from '@/services/api'

vi.mock('@/store/authStore', () => ({
  useAuthStore: vi.fn(),
}))

vi.mock('@/services/api', () => ({
  api: {
    getNotificationsUnreadCount: vi.fn().mockResolvedValue({ unread_count: 0 }),
  },
}))

const mockUser: User = {
  id: 1,
  email: 'student@test.com',
  display_name: 'Test Student',
  role: 'STUDENT',
  is_active: true,
  created_at: '2024-01-01T00:00:00Z',
  updated_at: '2024-01-01T00:00:00Z',
}

const renderLayout = (user: User | null) => {
  ;(authStore.useAuthStore as any).mockReturnValue({
    user,
    clearAuth: vi.fn(),
    csrfToken: user ? 'test-csrf' : null,
    isAuthenticated: !!user,
    isLoading: false,
  })

  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false, gcTime: 0 },
    },
  })

  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter>
        <Layout />
      </MemoryRouter>
    </QueryClientProvider>
  )
}

describe('Layout', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    ;(api.getNotificationsUnreadCount as any).mockResolvedValue({ unread_count: 0 })
  })

  it('shows member navigation for STUDENT role', async () => {
    renderLayout(mockUser)

    await waitFor(() => {
      expect(screen.getByText('Dashboard')).toBeInTheDocument()
      expect(screen.getByText('Reports')).toBeInTheDocument()
      expect(screen.getByText('Matching')).toBeInTheDocument()
      expect(screen.getByText('Claims')).toBeInTheDocument()
      expect(screen.queryByText('Pending Registrations')).not.toBeInTheDocument()
      expect(screen.queryByText('Settings')).not.toBeInTheDocument()
    })
  })

  it('shows admin navigation for ADMIN role', async () => {
    const adminUser: User = { ...mockUser, role: 'ADMIN' }
    renderLayout(adminUser)

    await waitFor(() => {
      expect(screen.getByText('Dashboard')).toBeInTheDocument()
      expect(screen.getByText('Reports')).toBeInTheDocument()
      expect(screen.getByText('Matching')).toBeInTheDocument()
      expect(screen.getByText('Claims')).toBeInTheDocument()
      expect(screen.getByText('Pending Registrations')).toBeInTheDocument()
      expect(screen.getByText('Settings')).toBeInTheDocument()
    })
  })

  it('shows admin navigation for SUPERADMIN role', async () => {
    const superAdminUser: User = { ...mockUser, role: 'SUPERADMIN' }
    renderLayout(superAdminUser)

    await waitFor(() => {
      expect(screen.getByText('Pending Registrations')).toBeInTheDocument()
      expect(screen.getByText('Settings')).toBeInTheDocument()
    })
  })

  it('shows admin navigation for MODERATOR role (reviewer)', async () => {
    const moderatorUser: User = { ...mockUser, role: 'MODERATOR' }
    renderLayout(moderatorUser)

    await waitFor(() => {
      expect(screen.getByText('Pending Registrations')).toBeInTheDocument()
      expect(screen.getByText('Settings')).toBeInTheDocument()
    })
  })

  it('shows member navigation for STAFF role (not reviewer)', async () => {
    const staffUser: User = { ...mockUser, role: 'STAFF' }
    renderLayout(staffUser)

    await waitFor(() => {
      expect(screen.queryByText('Pending Registrations')).not.toBeInTheDocument()
      expect(screen.queryByText('Settings')).not.toBeInTheDocument()
    })
  })

  it('handles null user (not logged in)', async () => {
    renderLayout(null)

    await waitFor(() => {
      expect(screen.getByText('Dashboard')).toBeInTheDocument()
      expect(screen.queryByText('Settings')).not.toBeInTheDocument()
    })
  })
})