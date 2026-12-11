import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export interface User {
  id: number
  email: string
  display_name: string
  role: 'STUDENT' | 'STAFF' | 'MODERATOR' | 'ADMIN' | 'SUPERADMIN'
  usn?: string
  department?: string
  phone?: string
  avatar_url?: string
  is_active: boolean
  created_at: string
  updated_at: string
}

interface AuthState {
  user: User | null
  csrfToken: string | null
  isAuthenticated: boolean
  isLoading: boolean
  setAuth: (user: User, csrfToken: string) => void
  clearAuth: () => void
  setLoading: (loading: boolean) => void
  updateUser: (user: Partial<User>) => void
  logout: () => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      csrfToken: null,
      isAuthenticated: false,
      isLoading: false,
      setAuth: (user, csrfToken) =>
        set({
          user,
          csrfToken,
          isAuthenticated: true,
          isLoading: false,
        }),
      clearAuth: () =>
        set({
          user: null,
          csrfToken: null,
          isAuthenticated: false,
          isLoading: false,
        }),
      setLoading: (isLoading) => set({ isLoading }),
      updateUser: (userData) =>
        set((state) => ({
          user: state.user ? { ...state.user, ...userData } : null,
        })),
      logout: () =>
        set({
          user: null,
          csrfToken: null,
          isAuthenticated: false,
          isLoading: false,
        }),
    }),
    {
      name: 'nexa-trace-auth',
      partialize: (state) => ({
        user: state.user,
        csrfToken: state.csrfToken,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
)