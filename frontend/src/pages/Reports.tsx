import { useState, useEffect } from 'react'
import { useSearchParams, useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '@/services/api'
import { useAuthStore } from '@/store/authStore'
import { Search, Filter, Plus, PackageSearch, MapPin, CheckCircle, AlertTriangle, Eye, Edit, Trash2, Loader2 } from 'lucide-react'
import { isAdmin, isReviewer } from '@/utils/roles'
import { formatDistanceToNow } from 'date-fns'

interface Report {
  id: number
  type: 'LOST' | 'FOUND'
  title: string
  description: string
  category: { id: number; name: string; color: string }
  location: { id: number; name: string; building: { name: string } }
  status: 'REPORTED' | 'ACTIVE' | 'CLAIM_REQUESTED' | 'UNDER_VERIFICATION' | 'APPROVED' | 'RETURNED' | 'REJECTED' | 'DISPUTED' | 'EXPIRED' | 'ARCHIVED'
  images: string[]
  created_at: string
  updated_at: string
  reporter: { id: number; display_name: string; email: string }
  match_score?: number
}

interface ReportsResponse {
  reports: Report[]
  total: number
  page: number
  per_page: number
  total_pages: number
}

interface ReportFilters {
  type?: 'LOST' | 'FOUND'
  mine?: boolean
  category_id?: number
  location_id?: number
  status?: string
  search?: string
  page?: number
  per_page?: number
  sort_by?: string
  sort_order?: 'asc' | 'desc'
}

const statusConfig: Record<string, { label: string; icon: React.ComponentType<{ className?: string }>; color: string }> = {
  REPORTED: { label: 'Reported', icon: AlertTriangle, color: 'text-laser bg-laser/10 border-laser/20' },
  ACTIVE: { label: 'Active', icon: AlertTriangle, color: 'text-laser bg-laser/10 border-laser/20' },
  CLAIM_REQUESTED: { label: 'Claim Requested', icon: AlertTriangle, color: 'text-yellow-400 bg-yellow-500/10 border-yellow-500/20' },
  UNDER_VERIFICATION: { label: 'Under Review', icon: AlertTriangle, color: 'text-purple-400 bg-purple-500/10 border-purple-500/20' },
  APPROVED: { label: 'Approved', icon: CheckCircle, color: 'text-green-400 bg-green-500/10 border-green-500/20' },
  RETURNED: { label: 'Returned', icon: CheckCircle, color: 'text-blue-400 bg-blue-500/10 border-blue-500/20' },
  REJECTED: { label: 'Rejected', icon: AlertTriangle, color: 'text-rose-400 bg-rose-500/10 border-rose-500/20' },
  DISPUTED: { label: 'Disputed', icon: AlertTriangle, color: 'text-orange-400 bg-orange-500/10 border-orange-500/20' },
  EXPIRED: { label: 'Expired', icon: AlertTriangle, color: 'text-gray-400 bg-gray-500/10 border-gray-500/20' },
  ARCHIVED: { label: 'Archived', icon: CheckCircle, color: 'text-chrome-dark bg-chrome/10 border-chrome/20' },
}

export function Reports() {
  const [filters, setFilters] = useState<ReportFilters>({
    page: 1,
    per_page: 10,
    sort_by: 'created_at',
    sort_order: 'desc',
  })
  const [searchQuery, setSearchQuery] = useState('')
  const [showFilters, setShowFilters] = useState(false)
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { user } = useAuthStore()

  useEffect(() => {
    const type = searchParams.get('type')
    const mine = searchParams.get('mine')
    setFilters(prev => ({
      ...prev,
      type: (type === 'LOST' || type === 'FOUND') ? type : undefined,
      mine: mine === 'true',
      page: 1,
    }))
  }, [searchParams])

  const { data, isLoading, error } = useQuery({
    queryKey: ['reports', filters],
    queryFn: async () => {
      const params = new URLSearchParams()
      Object.entries(filters).forEach(([key, value]) => {
        if (value !== undefined && value !== '') {
          params.append(key, String(value))
        }
      })
      const response = await api.getReports(Object.fromEntries(params))
      return response as ReportsResponse
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => api.deleteReport(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['reports'] })
    },
  })

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    setFilters(prev => ({ ...prev, search: searchQuery, page: 1 }))
  }

  const handleFilterChange = (key: keyof ReportFilters, value: string | number | boolean | undefined) => {
    setFilters(prev => ({ ...prev, [key]: value, page: 1 }))
    if (key === 'type' || key === 'mine') {
      navigate(`?${key}=${value === undefined ? '' : value}`, { replace: true })
    }
  }

  const clearFilters = () => {
    setFilters({
      page: 1,
      per_page: 10,
      sort_by: 'created_at',
      sort_order: 'desc',
    })
    setSearchQuery('')
  }

  const hasActiveFilters = filters.type || filters.mine || filters.category_id || filters.location_id || filters.status || filters.search

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-4 border-chrome border-t-laser"></div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="card p-8 text-center">
        <AlertTriangle className="w-12 h-12 text-laser mx-auto mb-4" />
        <h3 className="text-lg font-semibold text-chrome mb-2">Failed to load reports</h3>
        <p className="text-chrome-dark mb-4">Please try again later.</p>
        <button
          onClick={() => queryClient.invalidateQueries({ queryKey: ['reports'] })}
          className="btn-primary"
        >
          Retry
        </button>
      </div>
    )
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-chrome">Reports</h1>
          <p className="text-chrome-dark mt-1">Browse and manage lost & found reports</p>
        </div>
        <Link to="/reports/new" className="btn-primary">
          <Plus className="w-4 h-4" />
          New Report
        </Link>
      </div>

      {/* Search & Filters */}
      <div className="card">
        <div className="p-5 border-b border-chrome/20 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <form onSubmit={handleSearch} className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-chrome-dark" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search reports..."
              className="input pl-10"
            />
          </form>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowFilters(!showFilters)}
              className={`btn-secondary flex items-center gap-2 ${showFilters ? 'bg-laser/10 border-laser/30 text-laser' : ''}`}
            >
              <Filter className="w-4 h-4" />
              Filters
              {hasActiveFilters && (
                <span className="badge badge-laser">{Object.values(filters).filter(v => v).length}</span>
              )}
            </button>
            {hasActiveFilters && (
              <button onClick={clearFilters} className="btn-ghost text-sm">
                Clear
              </button>
            )}
          </div>
        </div>

        {showFilters && (
          <div className="p-5 border-t border-chrome/20 animate-slide-down">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div>
                <label className="label">Type</label>
                <select
                  value={filters.type || ''}
                  onChange={(e) => handleFilterChange('type', e.target.value || undefined)}
                  className="input"
                >
                  <option value="">All Types</option>
                  <option value="LOST">Lost</option>
                  <option value="FOUND">Found</option>
                </select>
              </div>
              <div>
                <label className="label">Mine</label>
                <label className="flex items-center gap-2 mt-1">
                  <input
                    type="checkbox"
                    checked={filters.mine === true}
                    onChange={(e) => handleFilterChange('mine', e.target.checked)}
                    className="checkbox checkbox-sm"
                  />
                  <span className="text-sm text-chrome-dark">My Reports Only</span>
                </label>
              </div>
              <div>
                <label className="label">Status</label>
                <select
                  value={filters.status || ''}
                  onChange={(e) => handleFilterChange('status', e.target.value || undefined)}
                  className="input"
                >
                  <option value="">All Statuses</option>
                  <option value="REPORTED">Reported</option>
                  <option value="ACTIVE">Active</option>
                  <option value="CLAIM_REQUESTED">Claim Requested</option>
                  <option value="UNDER_VERIFICATION">Under Verification</option>
                  <option value="APPROVED">Approved</option>
                  <option value="RETURNED">Returned</option>
                  <option value="REJECTED">Rejected</option>
                  <option value="DISPUTED">Disputed</option>
                  <option value="EXPIRED">Expired</option>
                  <option value="ARCHIVED">Archived</option>
                </select>
              </div>
              <div>
                <label className="label">Sort By</label>
                <select
                  value={filters.sort_by}
                  onChange={(e) => handleFilterChange('sort_by', e.target.value)}
                  className="input"
                >
                  <option value="created_at">Date Created</option>
                  <option value="updated_at">Last Updated</option>
                  <option value="title">Title</option>
                </select>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Reports Table */}
      <div className="card overflow-hidden">
        {data?.reports.length === 0 ? (
          <div className="p-12 text-center">
            <PackageSearch className="w-16 h-16 text-chrome/20 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-chrome mb-2">No reports found</h3>
            <p className="text-chrome-dark mb-6">{hasActiveFilters ? 'Try adjusting your filters' : 'Get started by creating a new report'}</p>
            {!hasActiveFilters && (
              <Link to="/reports/new" className="btn-primary inline-flex">
                <Plus className="w-4 h-4" />
                Create Report
              </Link>
            )}
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-chrome/20 bg-obsidian-lighter/50">
                    <th className="px-5 py-3 text-left text-xs font-semibold text-chrome-dark uppercase tracking-wider">Report</th>
                    <th className="px-5 py-3 text-left text-xs font-semibold text-chrome-dark uppercase tracking-wider hidden md:table-cell">Category</th>
                    <th className="px-5 py-3 text-left text-xs font-semibold text-chrome-dark uppercase tracking-wider hidden lg:table-cell">Location</th>
                    <th className="px-5 py-3 text-left text-xs font-semibold text-chrome-dark uppercase tracking-wider">Status</th>
                    <th className="px-5 py-3 text-left text-xs font-semibold text-chrome-dark uppercase tracking-wider hidden sm:table-cell">Reporter</th>
                    <th className="px-5 py-3 text-left text-xs font-semibold text-chrome-dark uppercase tracking-wider">Date</th>
                    <th className="px-5 py-3 text-right text-xs font-semibold text-chrome-dark uppercase tracking-wider">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-chrome/10">
                  {data?.reports.map((report) => (
                    <tr key={report.id} className="hover:bg-obsidian-lighter/50 transition-colors">
                      <td className="px-5 py-4">
                        <Link to={`/reports/${report.id}`} className="flex items-center gap-3">
                          <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${report.type === 'LOST' ? 'bg-laser/10' : 'bg-green-500/10'}`}>
                            {report.type === 'LOST' ? (
                              <AlertTriangle className="w-5 h-5 text-laser" />
                            ) : (
                              <CheckCircle className="w-5 h-5 text-green-400" />
                            )}
                          </div>
                          <div className="min-w-0">
                            <p className="text-sm font-medium text-chrome truncate">{report.title}</p>
                            <p className="text-xs text-chrome-dark truncate">{report.description}</p>
                          </div>
                        </Link>
                      </td>
                      <td className="px-5 py-4 hidden md:table-cell">
                        <span className={`badge px-2 py-1`} style={{ backgroundColor: `${report.category.color}20`, borderColor: `${report.category.color}40`, color: report.category.color }}>
                          {report.category.name}
                        </span>
                      </td>
                      <td className="px-5 py-4 hidden lg:table-cell">
                        <div className="flex items-center gap-1 text-sm text-chrome-dark">
                          <MapPin className="w-3.5 h-3.5 text-chrome-dark/50" />
                          <span>{report.location.building.name} - {report.location.name}</span>
                        </div>
                      </td>
                      <td className="px-5 py-4">
                        <span className={`badge flex items-center gap-1.5 ${statusConfig[report.status]?.color || 'badge-gray'}`}>
                          {(() => {
                            const Icon = statusConfig[report.status]?.icon;
                            return Icon ? <Icon className="w-3 h-3" /> : null;
                          })()}
                          {statusConfig[report.status]?.label || report.status}
                        </span>
                        {report.match_score && (
                          <span className="badge badge-yellow ml-1 text-xs">
                            Match: {report.match_score}%
                          </span>
                        )}
                      </td>
                      <td className="px-5 py-4 hidden sm:table-cell">
                        <div className="flex items-center gap-2">
                          <div className="w-6 h-6 rounded-full bg-laser/10 flex items-center justify-center">
                            <span className="text-xs font-medium text-laser">{report.reporter.display_name[0]}</span>
                          </div>
                          <span className="text-sm text-chrome-dark">{report.reporter.display_name}</span>
                        </div>
                      </td>
                      <td className="px-5 py-4">
                        <time className="text-sm text-chrome-dark" dateTime={report.created_at}>
                          {formatDistanceToNow(new Date(report.created_at), { addSuffix: true })}
                        </time>
                      </td>
                      <td className="px-5 py-4 text-right">
                        <div className="flex items-center justify-end gap-1">
                          <Link to={`/reports/${report.id}`} className="btn-ghost p-2" title="View">
                            <Eye className="w-4 h-4" />
                          </Link>
                          {(() => {
                            const isOwner = user && report.reporter.id === user.id
                            const canEdit = isOwner || isReviewer(user?.role)
                            const canDelete = isAdmin(user?.role)

                            return (
                              <>
                                {canEdit && <Link to={`/reports/${report.id}/edit`} className="btn-ghost p-2" title="Edit">
                                  <Edit className="w-4 h-4" />
                                </Link>}
                                {canDelete && (
                                  <button
                                    onClick={() => {
                                      if (confirm('Are you sure you want to delete this report?')) {
                                        deleteMutation.mutate(report.id)
                                      }
                                    }}
                                    disabled={deleteMutation.isPending}
                                    className="btn-ghost p-2 text-laser hover:bg-laser/5" title="Delete"
                                  >
                                    {deleteMutation.isPending && deleteMutation.variables === report.id ? (
                                      <Loader2 className="w-4 h-4 animate-spin" />
                                    ) : (
                                      <Trash2 className="w-4 h-4" />
                                    )}
                                  </button>
                                )}
                              </>
                            )
                          })()}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            {data && data.total_pages > 1 && (
              <div className="p-4 border-t border-chrome/20 flex items-center justify-between">
                <p className="text-sm text-chrome-dark">
                  Showing {(data.page - 1) * data.per_page + 1} to {Math.min(data.page * data.per_page, data.total)} of {data.total} reports
                </p>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setFilters(prev => ({ ...prev, page: prev.page! - 1 }))}
                    disabled={data.page === 1}
                    className="btn-secondary text-sm"
                  >
                    Previous
                  </button>
                  <button
                    onClick={() => setFilters(prev => ({ ...prev, page: prev.page! + 1 }))}
                    disabled={data.page === data.total_pages}
                    className="btn-secondary text-sm"
                  >
                    Next
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}