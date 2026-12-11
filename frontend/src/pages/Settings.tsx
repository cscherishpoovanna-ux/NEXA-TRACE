import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuthStore } from '@/store/authStore'
import { api } from '@/services/api'
import { Bell, Shield, Palette, Save, Loader2, AlertCircle, CheckCircle, User } from 'lucide-react'

interface UpdateProfileData {
  display_name?: string
  phone?: string
}

interface UpdatePasswordData {
  current_password: string
  new_password: string
  confirm_password: string
}

interface SettingsNotifications {
  email_notifications: boolean
  claim_updates: boolean
  match_alerts: boolean
  system_announcements: boolean
}

export function Settings() {
  const { user, updateUser } = useAuthStore()
  const queryClient = useQueryClient()
  const [activeTab, setActiveTab] = useState<'profile' | 'password' | 'notifications' | 'appearance'>('profile')
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null)

  // Profile form state
  const [profileForm, setProfileForm] = useState<UpdateProfileData>({
    display_name: user?.display_name || '',
    phone: user?.phone || '',
  })

  // Password form state
  const [passwordForm, setPasswordForm] = useState<UpdatePasswordData>({
    current_password: '',
    new_password: '',
    confirm_password: '',
  })

  // Notifications form state
  const [notifications, setNotifications] = useState<SettingsNotifications>({
    email_notifications: true,
    claim_updates: true,
    match_alerts: true,
    system_announcements: true,
  })

  // Appearance state
  const [theme, setTheme] = useState<'dark' | 'light' | 'system'>('dark')

  const profileMutation = useMutation({
    mutationFn: (data: UpdateProfileData) => api.updateProfile(data),
    onSuccess: (data) => {
      updateUser(data.user)
      queryClient.invalidateQueries({ queryKey: ['user'] })
      setMessage({ type: 'success', text: 'Profile updated successfully' })
    },
    onError: (err) => {
      const axiosError = err as {response?: {data?: {message?: string}}}
      setMessage({ type: 'error', text: axiosError.response?.data?.message || 'Failed to update profile' })
    },
  })

  const passwordMutation = useMutation({
    mutationFn: (data: UpdatePasswordData) => api.updatePassword(data),
    onSuccess: () => {
      setPasswordForm({ current_password: '', new_password: '', confirm_password: '' })
      setMessage({ type: 'success', text: 'Password updated successfully' })
    },
    onError: (err) => {
      const axiosError = err as {response?: {data?: {message?: string}}}
      setMessage({ type: 'error', text: axiosError.response?.data?.message || 'Failed to update password. Check your current password.' })
    },
  })

  const handleProfileSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    profileMutation.mutate(profileForm)
  }

  const handlePasswordSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (passwordForm.new_password !== passwordForm.confirm_password) {
      setMessage({ type: 'error', text: 'New passwords do not match' })
      return
    }
    if (passwordForm.new_password.length < 8) {
      setMessage({ type: 'error', text: 'Password must be at least 8 characters' })
      return
    }
    passwordMutation.mutate(passwordForm)
  }

  const handleNotificationChange = (key: keyof SettingsNotifications) => {
    setNotifications(prev => ({ ...prev, [key]: !prev[key] }))
  }

  const handleThemeChange = (newTheme: 'dark' | 'light' | 'system') => {
    setTheme(newTheme)
    // Apply theme to document
    if (newTheme === 'dark' || (newTheme === 'system' && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
      document.documentElement.classList.add('dark')
    } else {
      document.documentElement.classList.remove('dark')
    }
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-chrome">Settings</h1>
        <p className="text-chrome-dark mt-1">Manage your account preferences and settings</p>
      </div>

      {message && (
        <div className={`flex items-center gap-3 p-4 rounded-lg animate-slide-down ${
          message.type === 'success'
            ? 'bg-green-500/10 border border-green-500/30 text-green-400'
            : 'bg-laser/10 border border-laser/30 text-laser'
        }`}>
          {message.type === 'success' ? <CheckCircle className="w-5 h-5 flex-shrink-0" /> : <AlertCircle className="w-5 h-5 flex-shrink-0" />}
          <span>{message.text}</span>
          <button onClick={() => setMessage(null)} className="ml-auto text-chrome-dark hover:text-chrome">
            ✕
          </button>
        </div>
      )}

      {/* Tabs */}
      <div className="card">
        <div className="border-b border-chrome/20">
          <nav className="flex gap-1 p-1" aria-label="Settings tabs">
            <button
              onClick={() => setActiveTab('profile')}
              className={`tab-btn flex items-center gap-2 px-4 py-2.5 text-sm font-medium rounded-lg transition-colors ${
                activeTab === 'profile'
                  ? 'bg-laser text-white'
                  : 'text-chrome-dark hover:text-chrome hover:bg-obsidian-lighter'
              }`}
            >
              <User className="w-4 h-4" />
              Profile
            </button>
            <button
              onClick={() => setActiveTab('password')}
              className={`tab-btn flex items-center gap-2 px-4 py-2.5 text-sm font-medium rounded-lg transition-colors ${
                activeTab === 'password'
                  ? 'bg-laser text-white'
                  : 'text-chrome-dark hover:text-chrome hover:bg-obsidian-lighter'
              }`}
            >
              <Shield className="w-4 h-4" />
              Password
            </button>
            <button
              onClick={() => setActiveTab('notifications')}
              className={`tab-btn flex items-center gap-2 px-4 py-2.5 text-sm font-medium rounded-lg transition-colors ${
                activeTab === 'notifications'
                  ? 'bg-laser text-white'
                  : 'text-chrome-dark hover:text-chrome hover:bg-obsidian-lighter'
              }`}
            >
              <Bell className="w-4 h-4" />
              Notifications
            </button>
            <button
              onClick={() => setActiveTab('appearance')}
              className={`tab-btn flex items-center gap-2 px-4 py-2.5 text-sm font-medium rounded-lg transition-colors ${
                activeTab === 'appearance'
                  ? 'bg-laser text-white'
                  : 'text-chrome-dark hover:text-chrome hover:bg-obsidian-lighter'
              }`}
            >
              <Palette className="w-4 h-4" />
              Appearance
            </button>
          </nav>
        </div>

        <div className="p-6">
          {/* Profile Tab */}
          {activeTab === 'profile' && (
            <form onSubmit={handleProfileSubmit} className="space-y-6 max-w-xl">
              <div className="flex items-center gap-4">
                <div className="w-20 h-20 rounded-full bg-laser/10 flex items-center justify-center flex-shrink-0">
                  {user?.avatar_url ? (
                    <img src={user.avatar_url} alt={user.display_name} className="w-20 h-20 rounded-full" />
                  ) : (
                    <span className="text-2xl font-bold text-laser">{user?.display_name?.[0] || 'U'}</span>
                  )}
                </div>
                <div>
                  <h3 className="text-lg font-semibold text-chrome">{user?.display_name}</h3>
                  <p className="text-chrome-dark">{user?.email}</p>
                  <span className={`badge ${user?.role === 'STUDENT' ? 'badge-chrome' : user?.role === 'STAFF' ? 'badge-green' : user?.role === 'MODERATOR' ? 'badge-cyan' : user?.role === 'ADMIN' ? 'badge-yellow' : 'badge-laser'} mt-2 inline-block`}>
                    {user?.role}
                  </span>
                </div>
              </div>

              <div className="border-t border-chrome/20 pt-6">
                <h4 className="text-sm font-semibold text-chrome-dark uppercase tracking-wider mb-4">Personal Information</h4>
                <div className="space-y-4">
                  <div>
                    <label htmlFor="display_name" className="label">Display Name</label>
                    <input
                      id="display_name"
                      type="text"
                      value={profileForm.display_name}
                      onChange={(e) => setProfileForm(prev => ({ ...prev, display_name: e.target.value }))}
                      className="input"
                      disabled={profileMutation.isPending}
                    />
                  </div>
                  <div>
                    <label htmlFor="email" className="label">Email Address</label>
                    <input
                      id="email"
                      type="email"
                      value={user?.email || ''}
                      className="input bg-obsidian-lighter/50"
                      disabled
                    />
                    <p className="mt-1.5 text-xs text-chrome-dark/60">Email cannot be changed. Contact support for assistance.</p>
                  </div>
                  <div>
                    <label htmlFor="phone" className="label">Phone Number (Optional)</label>
                    <input
                      id="phone"
                      type="tel"
                      value={profileForm.phone}
                      onChange={(e) => setProfileForm(prev => ({ ...prev, phone: e.target.value }))}
                      className="input"
                      placeholder="+1 (555) 000-0000"
                      disabled={profileMutation.isPending}
                    />
                  </div>
                </div>
              </div>

              <div className="border-t border-chrome/20 pt-6">
                <h4 className="text-sm font-semibold text-chrome-dark uppercase tracking-wider mb-4">Account Info</h4>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
                  <div>
                    <p className="text-chrome-dark/60">Member Since</p>
                    <p className="text-chrome font-medium">{user?.created_at ? new Date(user.created_at).toLocaleDateString() : 'N/A'}</p>
                  </div>
                  <div>
                    <p className="text-chrome-dark/60">Last Updated</p>
                    <p className="text-chrome font-medium">{user?.updated_at ? new Date(user.updated_at).toLocaleDateString() : 'N/A'}</p>
                  </div>
                </div>
              </div>

              <div className="flex items-center justify-end gap-4 pt-4 border-t border-chrome/20">
                <button
                  type="button"
                  onClick={() => {
                    setProfileForm({ display_name: user?.display_name || '', phone: user?.phone || '' })
                    setMessage(null)
                  }}
                  className="btn-secondary"
                  disabled={profileMutation.isPending}
                >
                  Reset
                </button>
                <button
                  type="submit"
                  className="btn-primary"
                  disabled={profileMutation.isPending}
                >
                  {profileMutation.isPending ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Saving...
                    </>
                  ) : (
                    <>
                      <Save className="w-4 h-4" />
                      Save Changes
                    </>
                  )}
                </button>
              </div>
            </form>
          )}

          {/* Password Tab */}
          {activeTab === 'password' && (
            <form onSubmit={handlePasswordSubmit} className="space-y-6 max-w-xl">
              <div className="p-4 rounded-lg bg-yellow-500/10 border border-yellow-500/20">
                <div className="flex items-start gap-3">
                  <AlertCircle className="w-5 h-5 text-yellow-400 flex-shrink-0 mt-0.5" />
                  <div className="text-sm text-yellow-300">
                    <p className="font-medium">Password Security</p>
                    <p className="mt-1">Use a strong, unique password. Minimum 8 characters with mixed case, numbers, and symbols.</p>
                  </div>
                </div>
              </div>

              <div className="space-y-4">
                <div>
                  <label htmlFor="current_password" className="label">Current Password</label>
                  <input
                    id="current_password"
                    type="password"
                    value={passwordForm.current_password}
                    onChange={(e) => setPasswordForm(prev => ({ ...prev, current_password: e.target.value }))}
                    className="input"
                    disabled={passwordMutation.isPending}
                    autoComplete="current-password"
                  />
                </div>
                <div>
                  <label htmlFor="new_password" className="label">New Password</label>
                  <input
                    id="new_password"
                    type="password"
                    value={passwordForm.new_password}
                    onChange={(e) => setPasswordForm(prev => ({ ...prev, new_password: e.target.value }))}
                    className="input"
                    disabled={passwordMutation.isPending}
                    autoComplete="new-password"
                    minLength={8}
                  />
                  <p className="mt-1.5 text-xs text-chrome-dark/60">Must be at least 8 characters</p>
                </div>
                <div>
                  <label htmlFor="confirm_password" className="label">Confirm New Password</label>
                  <input
                    id="confirm_password"
                    type="password"
                    value={passwordForm.confirm_password}
                    onChange={(e) => setPasswordForm(prev => ({ ...prev, confirm_password: e.target.value }))}
                    className="input"
                    disabled={passwordMutation.isPending}
                    autoComplete="new-password"
                  />
                </div>
              </div>

              <div className="flex items-center justify-end gap-4 pt-4 border-t border-chrome/20">
                <button
                  type="button"
                  onClick={() => {
                    setPasswordForm({ current_password: '', new_password: '', confirm_password: '' })
                    setMessage(null)
                  }}
                  className="btn-secondary"
                  disabled={passwordMutation.isPending}
                >
                  Clear
                </button>
                <button
                  type="submit"
                  className="btn-primary"
                  disabled={passwordMutation.isPending}
                >
                  {passwordMutation.isPending ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Updating...
                    </>
                  ) : (
                    <>
                      <Shield className="w-4 h-4" />
                      Update Password
                    </>
                  )}
                </button>
              </div>
            </form>
          )}

          {/* Notifications Tab */}
          {activeTab === 'notifications' && (
            <div className="space-y-6 max-w-xl">
              <h4 className="text-sm font-semibold text-chrome-dark uppercase tracking-wider mb-4">Notification Preferences</h4>
              <div className="space-y-4">
                <label className="flex items-center justify-between cursor-pointer p-4 rounded-lg hover:bg-obsidian-lighter/50 transition-colors">
                  <div className="flex items-center gap-3">
                    <div className="p-2 rounded-lg bg-chrome/10">
                      <Bell className="w-5 h-5 text-chrome" />
                    </div>
                    <div>
                      <p className="font-medium text-chrome">Email Notifications</p>
                      <p className="text-sm text-chrome-dark/60">Receive email notifications for important updates</p>
                    </div>
                  </div>
                  <input
                    type="checkbox"
                    checked={notifications.email_notifications}
                    onChange={() => handleNotificationChange('email_notifications')}
                    className="w-5 h-5 accent-laser rounded border-chrome/30"
                  />
                </label>

                <label className="flex items-center justify-between cursor-pointer p-4 rounded-lg hover:bg-obsidian-lighter/50 transition-colors">
                  <div className="flex items-center gap-3">
                    <div className="p-2 rounded-lg bg-blue-500/10">
                      <CheckCircle className="w-5 h-5 text-blue-400" />
                    </div>
                    <div>
                      <p className="font-medium text-chrome">Claim Updates</p>
                      <p className="text-sm text-chrome-dark/60">Notifications when your claims are reviewed or updated</p>
                    </div>
                  </div>
                  <input
                    type="checkbox"
                    checked={notifications.claim_updates}
                    onChange={() => handleNotificationChange('claim_updates')}
                    className="w-5 h-5 accent-laser rounded border-chrome/30"
                  />
                </label>

                <label className="flex items-center justify-between cursor-pointer p-4 rounded-lg hover:bg-obsidian-lighter/50 transition-colors">
                  <div className="flex items-center gap-3">
                    <div className="p-2 rounded-lg bg-yellow-500/10">
                      <AlertCircle className="w-5 h-5 text-yellow-400" />
                    </div>
                    <div>
                      <p className="font-medium text-chrome">Match Alerts</p>
                      <p className="text-sm text-chrome-dark/60">Get notified when new potential matches are found for your items</p>
                    </div>
                  </div>
                  <input
                    type="checkbox"
                    checked={notifications.match_alerts}
                    onChange={() => handleNotificationChange('match_alerts')}
                    className="w-5 h-5 accent-laser rounded border-chrome/30"
                  />
                </label>

                <label className="flex items-center justify-between cursor-pointer p-4 rounded-lg hover:bg-obsidian-lighter/50 transition-colors">
                  <div className="flex items-center gap-3">
                    <div className="p-2 rounded-lg bg-purple-500/10">
                      <User className="w-5 h-5 text-purple-400" />
                    </div>
                    <div>
                      <p className="font-medium text-chrome">System Announcements</p>
                      <p className="text-sm text-chrome-dark/60">Important system updates and maintenance notifications</p>
                    </div>
                  </div>
                  <input
                    type="checkbox"
                    checked={notifications.system_announcements}
                    onChange={() => handleNotificationChange('system_announcements')}
                    className="w-5 h-5 accent-laser rounded border-chrome/30"
                  />
                </label>
              </div>
            </div>
          )}

          {/* Appearance Tab */}
          {activeTab === 'appearance' && (
            <div className="space-y-6 max-w-xl">
              <h4 className="text-sm font-semibold text-chrome-dark uppercase tracking-wider mb-4">Theme</h4>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {(['dark', 'light', 'system'] as const).map((t) => (
                  <button
                    key={t}
                    onClick={() => handleThemeChange(t)}
                    className={`p-5 rounded-xl border-2 transition-all relative ${
                      theme === t
                        ? 'border-laser bg-laser/10'
                        : 'border-chrome/20 hover:border-chrome/40 hover:bg-obsidian-lighter/50'
                    }`}
                  >
                    {theme === t && (
                      <div className="absolute top-2 right-2 w-5 h-5 rounded-full bg-laser flex items-center justify-center">
                        <CheckCircle className="w-3 h-3 text-white" />
                      </div>
                    )}
                    <div className="flex flex-col items-center gap-3">
                      <div className={`w-12 h-12 rounded-lg flex items-center justify-center ${
                        t === 'dark' ? 'bg-obsidian-lighter border border-chrome/20' :
                        t === 'light' ? 'bg-white border border-chrome/20' :
                        'bg-gradient-to-br from-obsidian-lighter to-white border border-chrome/20'
                      }`}>
                        {t === 'dark' && <span className="text-2xl">🌙</span>}
                        {t === 'light' && <span className="text-2xl">☀️</span>}
                        {t === 'system' && <span className="text-2xl">💻</span>}
                      </div>
                      <span className="font-medium text-chrome capitalize">{t}</span>
                      <span className="text-xs text-chrome-dark/60 text-center">
                        {t === 'dark' ? 'Always dark' : t === 'light' ? 'Always light' : 'Follow system'}
                      </span>
                    </div>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}