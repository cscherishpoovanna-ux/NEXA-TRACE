import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { useAuthStore } from '@/store/authStore'
import { LogOut, LayoutDashboard, FileText, PackageSearch, Settings, User, Menu, X, UserCheck, Bell, Loader2 } from 'lucide-react'
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '@/services/api'
import { isReviewer } from '@/utils/roles'

interface NavItem {
  name: string
  href: string
  icon: React.ComponentType<{ className?: string }>
  adminOnly?: boolean
}

const memberNavigation: NavItem[] = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Reports', href: '/reports', icon: FileText },
  { name: 'Matching', href: '/matching', icon: PackageSearch },
  { name: 'Claims', href: '/claims', icon: User },
]

const adminNavigation: NavItem[] = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Reports', href: '/reports', icon: FileText },
  { name: 'Matching', href: '/matching', icon: PackageSearch },
  { name: 'Claims', href: '/claims', icon: User },
  { name: 'Pending Registrations', href: '/admin/registrations', icon: UserCheck, adminOnly: true },
  { name: 'Settings', href: '/settings', icon: Settings, adminOnly: true },
]

export function Layout() {
  const { user, clearAuth } = useAuthStore()
  const navigate = useNavigate()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  const handleLogout = () => {
    clearAuth()
    navigate('/login')
  }

  const roleColors: Record<string, string> = {
    STUDENT: 'badge-chrome',
    STAFF: 'badge-green',
    MODERATOR: 'badge-cyan',
    ADMIN: 'badge-yellow',
    SUPERADMIN: 'badge-laser',
  }

  // Fetch unread notification count
  const { data: notificationData, isLoading: isLoadingNotifications } = useQuery({
    queryKey: ['notifications', 'unread-count'],
    queryFn: () => api.getNotificationsUnreadCount(),
    retry: false,
    refetchInterval: 30000, // Refresh every 30 seconds
  })

  const unreadCount = notificationData?.unread_count || 0

  return (
    <div className="min-h-screen bg-obsidian flex">
      {/* Mobile sidebar overlay */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 bg-obsidian/80 z-40 lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed lg:static inset-y-0 left-0 z-50 w-64 bg-obsidian-light border-r border-chrome/20 transform transition-transform duration-300 ease-in-out lg:translate-x-0 ${
          mobileMenuOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex flex-col h-full">
          {/* Logo */}
          <div className="flex items-center justify-between h-16 px-4 border-b border-chrome/20">
            <NavLink to="/dashboard" className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-lg bg-laser flex items-center justify-center">
                <span className="text-white font-bold text-lg">N</span>
              </div>
              <span className="font-semibold text-chrome text-xl">NEXA TRACE</span>
            </NavLink>
            <button
              className="lg:hidden text-chrome hover:text-chrome-light p-2"
              onClick={() => setMobileMenuOpen(false)}
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Navigation */}
          <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
            {(isReviewer(user?.role) ? adminNavigation : memberNavigation).map(
              (item) => {
                if (item.adminOnly && !isReviewer(user?.role)) return null
                const Icon = item.icon
                return (
                  <NavLink
                    key={item.name}
                    to={item.href}
                    className={({ isActive }) =>
                      `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-200 ${
                        isActive
                          ? 'bg-laser/10 text-laser border border-laser/20'
                          : 'text-chrome-dark hover:text-chrome hover:bg-obsidian-lighter'
                      }`
                    }
                    onClick={() => setMobileMenuOpen(false)}
                  >
                    <Icon className="w-5 h-5 flex-shrink-0" />
                    {item.name}
                  </NavLink>
                )
              }
            )}
          </nav>

          {/* User info & logout */}
          <div className="p-3 border-t border-chrome/20">
            <div className="flex items-center gap-3 px-3 py-2">
              <div className="w-8 h-8 rounded-full bg-laser/10 flex items-center justify-center">
                <User className="w-4 h-4 text-laser" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-chrome truncate">{user?.display_name}</p>
                <p className="text-xs text-chrome-dark truncate">{user?.email}</p>
              </div>
              <span className={`${roleColors[user?.role || 'STUDENT']} text-xs`}>
                {user?.role}
              </span>
            </div>
            <button
              onClick={handleLogout}
              className="w-full flex items-center justify-center gap-2 px-3 py-2 mt-2 text-sm font-medium text-chrome-dark hover:text-laser hover:bg-laser/5 rounded-lg transition-colors"
            >
              <LogOut className="w-4 h-4" />
              Logout
            </button>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <div className="flex-1 flex flex-col lg:ml-0 min-w-0">
        {/* Top bar */}
        <header className="h-16 bg-obsidian-light border-b border-chrome/20 sticky top-0 z-30">
          <div className="flex items-center justify-between h-full px-4 lg:px-6">
            <button
              className="lg:hidden p-2 text-chrome hover:text-chrome-light rounded-lg hover:bg-obsidian-lighter"
              onClick={() => setMobileMenuOpen(true)}
            >
              <Menu className="w-6 h-6" />
            </button>

            <div className="flex-1 lg:flex-none">
              <h1 className="text-lg font-semibold text-chrome">NEXA TRACE</h1>
            </div>

            <div className="flex items-center gap-4">
              {/* Notification Bell */}
              <button
                onClick={() => navigate('/notifications')}
                className="relative p-2 text-chrome-dark hover:text-laser hover:bg-obsidian-lighter rounded-lg transition-colors"
                title="Notifications"
              >
                {isLoadingNotifications ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : (
                  <Bell className="w-5 h-5" />
                )}
                {unreadCount > 0 && (
                  <span className="absolute -top-1 -right-1 flex items-center justify-center w-5 h-5 text-xs font-semibold text-white bg-laser rounded-full border-2 border-obsidian-light">
                    {unreadCount > 99 ? '99+' : unreadCount}
                  </span>
                )}
              </button>

              {/* User avatar dropdown could go here */}
            </div>
          </div>
        </header>

        {/* Page content */}
        <main className="flex-1 p-4 lg:p-6 overflow-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}