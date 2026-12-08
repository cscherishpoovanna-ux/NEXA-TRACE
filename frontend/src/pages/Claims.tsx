import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '@/services/api'
import { Search, Filter, PackageSearch, CheckCircle, AlertTriangle, Clock, Eye, Check, X, Loader2, MapPin } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'

interface Claim {
  id: number
  status: 'PENDING' | 'VERIFIED' | 'APPROVED' | 'REJECTED' | 'COMPLETED'
  claim_note: string
  reviewer_note?: string
  created_at: string
  updated_at: string
  claimant: { id: number; display_name: string; email: string; phone?: string; avatar_url?: string }
  report: {
    id: number
    title: string
    type: 'LOST' | 'FOUND'
    category: { name: string; color: string }
    location: { name: string; building: { name: string } }
    images: string[]
    reporter: { id: number; display_name: string; email: string }
  }
}

interface ClaimsResponse {
  claims: Claim[]
  total: number
  page: number
  per_page: number
  total_pages: number
}

interface ClaimFilters {
  status?: string
  page?: number
  per_page?: number
  sort_by?: string
  sort_order?: 'asc' | 'desc'
}

const statusConfig: Record<string, { label: string; icon: React.ComponentType<{ className?: string }>; color: string; bgColor: string }> = {
  PENDING: { label: 'Pending', icon: Clock, color: 'text-orange-400', bgColor: 'bg-orange-500/10 border-orange-500/20' },
  VERIFIED: { label: 'Verified', icon: CheckCircle, color: 'text-blue-400', bgColor: 'bg-blue-500/10 border-blue-500/20' },
  APPROVED: { label: 'Approved', icon: CheckCircle, color: 'text-green-400', bgColor: 'bg-green-500/10 border-green-500/20' },
  REJECTED: { label: 'Rejected', icon: AlertTriangle, color: 'text-laser', bgColor: 'bg-laser/10 border-laser/20' },
  COMPLETED: { label: 'Completed', icon: CheckCircle, color: 'text-chrome', bgColor: 'bg-chrome/10 border-chrome/20' },
}

export function Claims() {
  const [filters, setFilters] = useState<ClaimFilters>({
    page: 1,
    per_page: 10,
    sort_by: 'created_at',
    sort_order: 'desc',
  })
  const [showFilters, setShowFilters] = useState(false)
  const queryClient = useQueryClient()

  const { data, isLoading, error } = useQuery({
    queryKey: ['claims', filters],
    queryFn: async () => {
      const params = new URLSearchParams()
      Object.entries(filters).forEach(([key, value]) => {
        if (value !== undefined && value !== '') {
          params.append(key, String(value))
        }
      })
      const response = await api.getClaims(Object.fromEntries(params))
      return response as ClaimsResponse
    },
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: { status: string; reviewer_note?: string } }) =>
      api.updateClaim(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['claims'] })
      queryClient.invalidateQueries({ queryKey: ['reports'] })
    },
  })

  const handleFilterChange = (key: keyof ClaimFilters, value: string | number | undefined) => {
    setFilters(prev => ({ ...prev, [key]: value, page: 1 }))
  }

  const clearFilters = () => {
    setFilters({
      page: 1,
      per_page: 10,
      sort_by: 'created_at',
      sort_order: 'desc',
    })
  }

  const hasActiveFilters = filters.status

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
        <h3 className="text-lg font-semibold text-chrome mb-2">Failed to load claims</h3>
        <p className="text-chrome-dark mb-4">Please try again later.</p>
        <button
          onClick={() => queryClient.invalidateQueries({ queryKey: ['claims'] })}
          className="btn-primary"
        >
          Retry
        </button>
      </div>
    )
  }

  const handleStatusUpdate = (claimId: number, newStatus: string, note?: string) => {
    if (newStatus === 'REJECTED' && !note) {
      const reason = prompt('Please provide a reason for rejection:')
      if (reason === null) return
      updateMutation.mutate({ id: claimId, data: { status: newStatus, reviewer_note: reason } })
    } else if (newStatus === 'APPROVED' || newStatus === 'VERIFIED') {
      const reviewerNote = prompt('Add a reviewer note (optional):')
      updateMutation.mutate({ id: claimId, data: { status: newStatus, reviewer_note: reviewerNote || undefined } })
    } else {
      updateMutation.mutate({ id: claimId, data: { status: newStatus } })
    }
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-chrome">Claims Management</h1>
          <p className="text-chrome-dark mt-1">Review and manage item claims</p>
        </div>
      </div>

      {/* Filters */}
      <div className="card">
        <div className="p-5 border-b border-chrome/20 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-chrome-dark" />
            <input
              type="text"
              placeholder="Search claims..."
              className="input pl-10"
            />
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowFilters(!showFilters)}
              className={`btn-secondary flex items-center gap-2 ${showFilters ? 'bg-laser/10 border-laser/30 text-laser' : ''}`}
            >
              <Filter className="w-4 h-4" />
              Filters
              {hasActiveFilters && <span className="badge badge-laser">1</span>}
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
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="label">Status</label>
                <select
                  value={filters.status || ''}
                  onChange={(e) => handleFilterChange('status', e.target.value || undefined)}
                  className="input"
                >
                  <option value="">All Statuses</option>
                  <option value="PENDING">Pending</option>
                  <option value="VERIFIED">Verified</option>
                  <option value="APPROVED">Approved</option>
                  <option value="REJECTED">Rejected</option>
                  <option value="COMPLETED">Completed</option>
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
                </select>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Claims List */}
      <div className="card overflow-hidden">
        {data?.claims.length === 0 ? (
          <div className="p-12 text-center">
            <PackageSearch className="w-16 h-16 text-chrome/20 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-chrome mb-2">No claims found</h3>
            <p className="text-chrome-dark mb-6">{hasActiveFilters ? 'Try adjusting your filters' : 'No claims have been filed yet'}</p>
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-chrome/20 bg-obsidian-lighter/50">
                    <th className="px-5 py-3 text-left text-xs font-semibold text-chrome-dark uppercase tracking-wider">Claim</th>
                    <th className="px-5 py-3 text-left text-xs font-semibold text-chrome-dark uppercase tracking-wider hidden md:table-cell">Report</th>
                    <th className="px-5 py-3 text-left text-xs font-semibold text-chrome-dark uppercase tracking-wider hidden lg:table-cell">Claimant</th>
                    <th className="px-5 py-3 text-left text-xs font-semibold text-chrome-dark uppercase tracking-wider">Status</th>
                    <th className="px-5 py-3 text-left text-xs font-semibold text-chrome-dark uppercase tracking-wider hidden sm:table-cell">Date</th>
                    <th className="px-5 py-3 text-right text-xs font-semibold text-chrome-dark uppercase tracking-wider">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-chrome/10">
                  {data?.claims.map((claim) => (
                    <tr key={claim.id} className="hover:bg-obsidian-lighter/50 transition-colors">
                      <td className="px-5 py-4">
                        <div className="flex items-start gap-3">
                          <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${claim.report.type === 'LOST' ? 'bg-laser/10' : 'bg-green-500/10'}`}>
                            {claim.report.type === 'LOST' ? (
                              <AlertTriangle className="w-5 h-5 text-laser" />
                            ) : (
                              <CheckCircle className="w-5 h-5 text-green-400" />
                            )}
                          </div>
                          <div className="min-w-0">
                            <Link to={`/reports/${claim.report.id}`} className="font-medium text-chrome hover:text-laser block truncate">
                              {claim.report.title}
                            </Link>
                            <p className="text-xs text-chrome-dark truncate">{claim.claim_note || 'No note provided'}</p>
                          </div>
                        </div>
                      </td>
                      <td className="px-5 py-4 hidden md:table-cell">
                        <div>
                          <span className={`badge px-2 py-1`} style={{ backgroundColor: `${claim.report.category.color}20`, borderColor: `${claim.report.category.color}40`, color: claim.report.category.color }}>
                            {claim.report.category.name}
                          </span>
                          <p className="text-xs text-chrome-dark/60 mt-1">
                            <MapPin className="w-3 h-3 inline" />
                            {claim.report.location.building.name}
                          </p>
                        </div>
                      </td>
                      <td className="px-5 py-4 hidden lg:table-cell">
                        <div className="flex items-center gap-2">
                          <div className="w-8 h-8 rounded-full bg-laser/10 flex items-center justify-center">
                            {claim.claimant.avatar_url ? (
                              <img src={claim.claimant.avatar_url} alt={claim.claimant.display_name} className="w-8 h-8 rounded-full" />
                            ) : (
                              <span className="text-sm font-medium text-laser">{claim.claimant.display_name[0]}</span>
                            )}
                          </div>
                          <div className="min-w-0">
                            <p className="text-sm font-medium text-chrome truncate">{claim.claimant.display_name}</p>
                            <p className="text-xs text-chrome-dark truncate">{claim.claimant.email}</p>
                          </div>
                        </div>
                      </td>
                      <td className="px-5 py-4">
                        <span className={`badge flex items-center gap-1.5 ${statusConfig[claim.status]?.bgColor} ${statusConfig[claim.status]?.color} border`}>
                          {(() => {
                            const Icon = statusConfig[claim.status]?.icon;
                            return Icon ? <Icon className="w-3 h-3" /> : null;
                          })()}
                          {statusConfig[claim.status]?.label || claim.status}
                        </span>
                      </td>
                      <td className="px-5 py-4 hidden sm:table-cell">
                        <time className="text-sm text-chrome-dark" dateTime={claim.created_at}>
                          {formatDistanceToNow(new Date(claim.created_at), { addSuffix: true })}
                        </time>
                      </td>
                      <td className="px-5 py-4 text-right">
                        <div className="flex items-center justify-end gap-1">
                          <Link to={`/claims/${claim.id}`} className="btn-ghost p-2" title="View Details">
                            <Eye className="w-4 h-4" />
                          </Link>
                          {['PENDING', 'VERIFIED'].includes(claim.status) && (
                            <>
                              <button
                                onClick={() => handleStatusUpdate(claim.id, 'APPROVED')}
                                disabled={updateMutation.isPending && updateMutation.variables?.id === claim.id}
                                className="btn-ghost p-2 text-green-400 hover:bg-green-500/10" title="Approve"
                              >
                                {updateMutation.isPending && updateMutation.variables?.id === claim.id ? (
                                  <Loader2 className="w-4 h-4 animate-spin" />
                                ) : (
                                  <Check className="w-4 h-4" />
                                )}
                              </button>
                              <button
                                onClick={() => handleStatusUpdate(claim.id, 'REJECTED')}
                                disabled={updateMutation.isPending && updateMutation.variables?.id === claim.id}
                                className="btn-ghost p-2 text-laser hover:bg-laser/10" title="Reject"
                              >
                                {updateMutation.isPending && updateMutation.variables?.id === claim.id ? (
                                  <Loader2 className="w-4 h-4 animate-spin" />
                                ) : (
                                  <X className="w-4 h-4" />
                                )}
                              </button>
                            </>
                          )}
                          {claim.status === 'APPROVED' && (
                            <button
                              onClick={() => handleStatusUpdate(claim.id, 'COMPLETED')}
                              disabled={updateMutation.isPending && updateMutation.variables?.id === claim.id}
                              className="btn-ghost p-2 text-chrome hover:bg-chrome/10" title="Mark Complete"
                            >
                              {updateMutation.isPending && updateMutation.variables?.id === claim.id ? (
                                <Loader2 className="w-4 h-4 animate-spin" />
                              ) : (
                                <CheckCircle className="w-4 h-4" />
                              )}
                            </button>
                          )}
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
                  Showing {(data.page - 1) * data.per_page + 1} to {Math.min(data.page * data.per_page, data.total)} of {data.total} claims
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