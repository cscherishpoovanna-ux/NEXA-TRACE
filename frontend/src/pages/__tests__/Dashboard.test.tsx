/* eslint-disable @typescript-eslint/no-explicit-any */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { Dashboard } from '../Dashboard'
import * as authStore from '@/store/authStore'
import { User } from '@/store/authStore'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { api } from '@/services/api'

vi.mock('@/store/authStore', () => ({
  useAuthStore: vi.fn(),
}))

vi.mock('@/services/api', () => ({
  api: {
    getReportStats: vi.fn(),
    getAdminStats: vi.fn(),
    getRecentReportActivity: vi.fn(),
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

const renderDashboard = (user: User | null) => {
  ;(authStore.useAuthStore as any).mockReturnValue({
    user,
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
        <Dashboard />
      </MemoryRouter>
    </QueryClientProvider>
  )
}

describe('Dashboard', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    ;(api.getReportStats as any).mockResolvedValue({
      totalReports: 10,
      lostItems: 5,
      foundItems: 3,
      matchedItems: 2,
      claimedItems: 1,
      pendingClaims: 0,
      myReports: 2,
      myClaims: 1,
    })
    ;(api.getAdminStats as any).mockResolvedValue({
      totalReports: 50,
      lostItems: 20,
      foundItems: 15,
      matchedItems: 10,
      claimedItems: 8,
      pendingClaims: 2,
      totalUsers: 100,
      pendingRegistrations: 5,
      myReports: 10,
      myClaims: 5,
    })
    ;(api.getRecentReportActivity as any).mockResolvedValue([])
  })

  it('shows member view for STUDENT role', async () => {
    renderDashboard(mockStudentUser)

    await waitFor(() => {
      expect(screen.getByText('Welcome back, Test Student!')).toBeInTheDocument()
    })
    expect(screen.getByText(/Here's what's happening with your lost & found items/)).toBeInTheDocument()

    expect(screen.getByText('My Reports')).toBeInTheDocument()
    expect(screen.getByText('Lost Items')).toBeInTheDocument()
    expect(screen.getByText('Found Items')).toBeInTheDocument()
    expect(screen.getByText('Matched')).toBeInTheDocument()
    expect(screen.getByText('Claimed')).toBeInTheDocument()
    expect(screen.getByText('My Claims')).toBeInTheDocument()
  })

  it('shows admin view for ADMIN role', async () => {
    const adminUser: User = { ...mockStudentUser, role: 'ADMIN' }
    renderDashboard(adminUser)

    await waitFor(() => {
      expect(screen.getByText('Welcome back, Test Student!')).toBeInTheDocument()
    })

    expect(screen.getByText('Total Users')).toBeInTheDocument()
    expect(screen.getByText('Pending Registrations')).toBeInTheDocument()
    expect(screen.getByText('Total Reports')).toBeInTheDocument()
  })

  it('shows admin view for SUPERADMIN role', async () => {
    const superAdminUser: User = { ...mockStudentUser, role: 'SUPERADMIN' }
    renderDashboard(superAdminUser)

    await waitFor(() => {
      expect(screen.getByText('Total Users')).toBeInTheDocument()
    })
    expect(screen.getByText('Pending Registrations')).toBeInTheDocument()
  })

  it('does not show admin stats for non-reviewer user', async () => {
    const staffUser: User = { ...mockStudentUser, role: 'STAFF' }
    renderDashboard(staffUser)

    await waitFor(() => {
      expect(screen.queryByText('Total Users')).not.toBeInTheDocument()
      expect(screen.queryByText('Pending Registrations')).not.toBeInTheDocument()
    })
  })

  it('displays role badge with correct role', async () => {
    renderDashboard(mockStudentUser)

    await waitFor(() => {
      const roleBadge = screen.getByText('STUDENT')
      expect(roleBadge).toBeInTheDocument()
    })
  })

  it('shows MODERATOR role badge correctly', async () => {
    const moderatorUser: User = { ...mockStudentUser, role: 'MODERATOR' }
    renderDashboard(moderatorUser)

    await waitFor(() => {
      expect(screen.getByText('MODERATOR')).toBeInTheDocument()
    })
  })
})