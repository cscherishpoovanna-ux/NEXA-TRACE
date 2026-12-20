import { useQuery } from '@tanstack/react-query'
import { useAuthStore } from '@/store/authStore'
import { api } from '@/services/api'
import { PackageSearch, CheckCircle, AlertTriangle, Clock, TrendingUp, Users, UserCheck, Shield, LayoutDashboard } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'
import { isReviewer } from '@/utils/roles'

interface DashboardStats {
  totalReports: number
  lostItems: number
  foundItems: number
  matchedItems: number
  claimedItems: number
  pendingClaims: number
  myReports: number
  myClaims: number
  totalUsers?: number
  pendingRegistrations?: number
}

interface RecentActivity {
  id: number
  type: 'report_created' | 'report_matched' | 'claim_filed' | 'claim_approved' | 'claim_rejected'
  title: string
  description: string
  timestamp: string
  reportId?: number
}

export function Dashboard() {
  const { user } = useAuthStore()
  const isReviewerUser = isReviewer(user?.role)

  const { data: stats, isLoading: statsLoading } = useQuery({
    queryKey: ['dashboardStats'],
    queryFn: async () => {
      const response = await api.getReportStats()
      return response as DashboardStats
    },
    retry: false,
  })

  const { data: adminStats, isLoading: adminStatsLoading } = useQuery({
    queryKey: ['adminStats'],
    queryFn: async () => {
      const response = await api.getAdminStats()
      return response as DashboardStats
    },
    enabled: isReviewerUser,
    retry: false,
  })

  const { data: activities, isLoading: activitiesLoading } = useQuery({
    queryKey: ['recentActivity'],
    queryFn: async () => {
      const response = await api.getRecentReportActivity(5)
      return Array.isArray(response) ? response as RecentActivity[] : []
    },
    retry: false,
  })

  // Use admin stats for admins, regular stats for members
  const displayStats = isReviewerUser ? adminStats : stats

  const memberStatCards = [
    {
      title: 'My Reports',
      value: displayStats?.myReports || 0,
      icon: LayoutDashboard,
      color: 'text-purple-400',
      bgColor: 'bg-purple-500/10',
      borderColor: 'border-purple-500/20',
    },
    {
      title: 'Lost Items',
      value: displayStats?.lostItems || 0,
      icon: AlertTriangle,
      color: 'text-laser',
      bgColor: 'bg-laser/10',
      borderColor: 'border-laser/20',
    },
    {
      title: 'Found Items',
      value: displayStats?.foundItems || 0,
      icon: CheckCircle,
      color: 'text-green-400',
      bgColor: 'bg-green-500/10',
      borderColor: 'border-green-500/20',
    },
    {
      title: 'Matched',
      value: displayStats?.matchedItems || 0,
      icon: TrendingUp,
      color: 'text-yellow-400',
      bgColor: 'bg-yellow-500/10',
      borderColor: 'border-yellow-500/20',
    },
    {
      title: 'Claimed',
      value: displayStats?.claimedItems || 0,
      icon: Users,
      color: 'text-blue-400',
      bgColor: 'bg-blue-500/10',
      borderColor: 'border-blue-500/20',
    },
    {
      title: 'My Claims',
      value: displayStats?.myClaims || 0,
      icon: Shield,
      color: 'text-pink-400',
      bgColor: 'bg-pink-500/10',
      borderColor: 'border-pink-500/20',
    },
  ]

  const adminStatCards = [
    {
      title: 'Total Users',
      value: displayStats?.totalUsers || 0,
      icon: Users,
      color: 'text-blue-400',
      bgColor: 'bg-blue-500/10',
      borderColor: 'border-blue-500/20',
    },
    {
      title: 'Pending Registrations',
      value: displayStats?.pendingRegistrations || 0,
      icon: Clock,
      color: 'text-orange-400',
      bgColor: 'bg-orange-500/10',
      borderColor: 'border-orange-500/20',
    },
    {
      title: 'Total Reports',
      value: displayStats?.totalReports || 0,
      icon: PackageSearch,
      color: 'text-chrome',
      bgColor: 'bg-chrome/10',
      borderColor: 'border-chrome/20',
    },
    {
      title: 'Lost Items',
      value: displayStats?.lostItems || 0,
      icon: AlertTriangle,
      color: 'text-laser',
      bgColor: 'bg-laser/10',
      borderColor: 'border-laser/20',
    },
    {
      title: 'Found Items',
      value: displayStats?.foundItems || 0,
      icon: CheckCircle,
      color: 'text-green-400',
      bgColor: 'bg-green-500/10',
      borderColor: 'border-green-500/20',
    },
    {
      title: 'Matched',
      value: displayStats?.matchedItems || 0,
      icon: TrendingUp,
      color: 'text-yellow-400',
      bgColor: 'bg-yellow-500/10',
      borderColor: 'border-yellow-500/20',
    },
    {
      title: 'Claimed',
      value: displayStats?.claimedItems || 0,
      icon: Users,
      color: 'text-blue-400',
      bgColor: 'bg-blue-500/10',
      borderColor: 'border-blue-500/20',
    },
    {
      title: 'Pending Claims',
      value: displayStats?.pendingClaims || 0,
      icon: UserCheck,
      color: 'text-orange-400',
      bgColor: 'bg-orange-500/10',
      borderColor: 'border-orange-500/20',
    },
  ]

  const statCards = isReviewerUser ? adminStatCards : memberStatCards

  const activityIcons: Record<string, React.ComponentType<{ className?: string }>> = {
    report_created: PackageSearch,
    report_matched: TrendingUp,
    claim_filed: Clock,
    claim_approved: CheckCircle,
    claim_rejected: AlertTriangle,
  }

  const activityColors: Record<string, string> = {
    report_created: 'text-chrome bg-chrome/10 border-chrome/20',
    report_matched: 'text-yellow-400 bg-yellow-500/10 border-yellow-500/20',
    claim_filed: 'text-blue-400 bg-blue-500/10 border-blue-500/20',
    claim_approved: 'text-green-400 bg-green-500/10 border-green-500/20',
    claim_rejected: 'text-laser bg-laser/10 border-laser/20',
  }

  if (statsLoading || adminStatsLoading || activitiesLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-4 border-chrome border-t-laser"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Welcome Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-chrome">Welcome back, {user?.display_name}!</h1>
          <p className="text-chrome-dark mt-1">
            {isReviewerUser
              ? "Here's an overview of the NEXA TRACE system."
              : "Here's what's happening with your lost & found items."
            }
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className={`badge ${user?.role === 'STUDENT' ? 'badge-chrome' : user?.role === 'STAFF' ? 'badge-green' : user?.role === 'MODERATOR' ? 'badge-cyan' : user?.role === 'ADMIN' ? 'badge-yellow' : 'badge-laser'}`}>
            {user?.role}
          </span>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
        {statCards.map((stat) => (
          <div key={stat.title} className="card p-5">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-chrome-dark">{stat.title}</p>
                <p className={`text-3xl font-bold ${stat.color} mt-1`}>{stat.value}</p>
              </div>
              <div className={`p-3 rounded-xl ${stat.bgColor} border ${stat.borderColor}`}>
                <stat.icon className={`w-6 h-6 ${stat.color}`} />
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Recent Activity */}
      <div className="card">
        <div className="p-5 border-b border-chrome/20 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-chrome">Recent Activity</h2>
          <a href="/reports" className="text-sm text-laser hover:text-laser-light font-medium">
            View All
          </a>
        </div>
        <div className="divide-y divide-chrome/10">
          {activities?.length === 0 ? (
            <div className="p-8 text-center text-chrome-dark">
              <PackageSearch className="w-12 h-12 mx-auto text-chrome/20 mb-4" />
              <p className="text-lg font-medium text-chrome">No recent activity</p>
              <p className="mt-1">Start by reporting a lost or found item</p>
            </div>
          ) : (
            activities?.map((activity) => {
              const Icon = activityIcons[activity.type] || PackageSearch
              return (
                <div key={activity.id} className="p-5 flex items-start gap-4 hover:bg-obsidian-lighter/50 transition-colors">
                  <div className={`p-2 rounded-lg ${activityColors[activity.type]} flex-shrink-0`}>
                    <Icon className="w-5 h-5" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-chrome">{activity.title}</p>
                    <p className="text-sm text-chrome-dark mt-0.5">{activity.description}</p>
                    <p className="text-xs text-chrome-dark/60 mt-1">
                      {formatDistanceToNow(new Date(activity.timestamp), { addSuffix: true })}
                    </p>
                  </div>
                </div>
              )
            })
          )}
        </div>
      </div>

      {/* Quick Actions */}
      <div className="card">
        <div className="p-5 border-b border-chrome/20">
          <h2 className="text-lg font-semibold text-chrome">Quick Actions</h2>
        </div>
        <div className="p-5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <a href="/reports/new?type=lost" className="card-hover p-5 flex flex-col items-center gap-3 text-center">
            <div className="p-3 rounded-xl bg-laser/10 border border-laser/20">
              <AlertTriangle className="w-6 h-6 text-laser" />
            </div>
            <span className="text-sm font-medium text-chrome">Report Lost Item</span>
            <span className="text-xs text-chrome-dark">Lost something on campus?</span>
          </a>
          <a href="/reports/new?type=found" className="card-hover p-5 flex flex-col items-center gap-3 text-center">
            <div className="p-3 rounded-xl bg-green-500/10 border border-green-500/20">
              <CheckCircle className="w-6 h-6 text-green-400" />
            </div>
            <span className="text-sm font-medium text-chrome">Report Found Item</span>
            <span className="text-xs text-chrome-dark">Found something on campus?</span>
          </a>
          <a href="/matching" className="card-hover p-5 flex flex-col items-center gap-3 text-center">
            <div className="p-3 rounded-xl bg-yellow-500/10 border border-yellow-500/20">
              <TrendingUp className="w-6 h-6 text-yellow-400" />
            </div>
            <span className="text-sm font-medium text-chrome">Run Matching</span>
            <span className="text-xs text-chrome-dark">Find potential matches</span>
          </a>
          <a href="/claims" className="card-hover p-5 flex flex-col items-center gap-3 text-center">
            <div className="p-3 rounded-xl bg-blue-500/10 border border-blue-500/20">
              <Users className="w-6 h-6 text-blue-400" />
            </div>
            <span className="text-sm font-medium text-chrome">View Claims</span>
            <span className="text-xs text-chrome-dark">Manage your claims</span>
          </a>
        </div>
      </div>
    </div>
  )
}