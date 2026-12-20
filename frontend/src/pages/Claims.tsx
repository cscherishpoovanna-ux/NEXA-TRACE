import { useEffect, useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api, getApiErrorMessage } from '@/services/api'
import { useAuthStore } from '@/store/authStore'
import { isAdmin, isReviewer } from '@/utils/roles'
import { Search, Filter, PackageSearch, CheckCircle, AlertTriangle, Clock, Eye, Check, X, Loader2, MapPin, History, Copy, CopyCheck } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'

type ClaimStatus = 'PENDING' | 'UNDER_REVIEW' | 'APPROVED' | 'REJECTED' | 'DISPUTED' | 'WITHDRAWN'

interface Claim {
  id: number
  status: ClaimStatus
  claim_note: string
  reviewer_note?: string
  created_at: string
  updated_at: string
  handover_at?: string | null
  ownership_verification_answer?: string
  claimant?: { id: number; display_name: string; email: string } | null
  report?: {
    id: number
    title: string
    type: 'LOST' | 'FOUND'
    category?: { id: number | null; name: string | null; color: string | null } | null
    location?: { id: number | null; name: string | null; building?: { name: string | null } | null } | null
    images: { file_path: string }[]
    reporter?: { id: number | null; display_name: string | null; email: string | null } | null
  }
}

interface Pagination {
  page: number
  per_page: number
  total_pages: number
  total_items: number
  has_next: boolean
  has_prev: boolean
}

interface ClaimsResponse {
  claims: Claim[]
  pagination: Pagination
}

interface ClaimFilters {
  status?: ClaimStatus
  search?: string
  page?: number
  per_page?: number
  sort_by?: 'created_at' | 'updated_at'
  sort_order?: 'asc' | 'desc'
}

const statusConfig: Record<ClaimStatus, { label: string; icon: React.ComponentType<{ className?: string }>; color: string; bgColor: string }> = {
  PENDING: { label: 'Pending', icon: Clock, color: 'text-orange-400', bgColor: 'bg-orange-500/10 border-orange-500/20' },
  UNDER_REVIEW: { label: 'Under Review', icon: History, color: 'text-blue-400', bgColor: 'bg-blue-500/10 border-blue-500/20' },
  APPROVED: { label: 'Approved', icon: CheckCircle, color: 'text-green-400', bgColor: 'bg-green-500/10 border-green-500/20' },
  REJECTED: { label: 'Rejected', icon: AlertTriangle, color: 'text-laser', bgColor: 'bg-laser/10 border-laser/20' },
  DISPUTED: { label: 'Disputed', icon: AlertTriangle, color: 'text-purple-400', bgColor: 'bg-purple-500/10 border-purple-500/20' },
  WITHDRAWN: { label: 'Withdrawn', icon: X, color: 'text-gray-400', bgColor: 'bg-gray-500/10 border-gray-500/20' },
}

const validStatusForTab: ClaimStatus[] = ['PENDING', 'UNDER_REVIEW', 'APPROVED', 'REJECTED', 'DISPUTED', 'WITHDRAWN']

function getErrorStatus(error: unknown): number | undefined {
  if (typeof error !== 'object' || error === null || !('response' in error)) return undefined

  const response = error.response
  if (typeof response !== 'object' || response === null || !('status' in response)) return undefined

  return typeof response.status === 'number' ? response.status : undefined
}

export function Claims() {
  const [filters, setFilters] = useState<ClaimFilters>({
    page: 1,
    per_page: 10,
    sort_by: 'created_at',
    sort_order: 'desc',
  })
  const [showFilters, setShowFilters] = useState(false)
  const [activeTab, setActiveTab] = useState<'my-claims' | 'review-queue'>('my-claims')
  const [handoverToken, setHandoverToken] = useState<string | null>(null)
  const [showHandoverModal, setShowHandoverModal] = useState(false)
  const [selectedClaimId, setSelectedClaimId] = useState<number | null>(null)
  const [copied, setCopied] = useState(false)
  const queryClient = useQueryClient()
  const { user } = useAuthStore()

  const isAdminUser = isAdmin(user?.role)
  const isReviewerUser = isReviewer(user?.role)

  const queryFn = async () => {
    const params = new URLSearchParams()
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== undefined && value !== '') {
        params.append(key, String(value))
      }
    })
    if (activeTab === 'my-claims') {
      params.append('role', 'my-claims')
    } else if (activeTab === 'review-queue') {
      params.append('role', 'reviewer')
    }
    const response = await api.getClaims(Object.fromEntries(params))
    return response as ClaimsResponse
  }

  const { data, isLoading, error } = useQuery({
    queryKey: ['claims', filters, activeTab],
    queryFn,
  })

  useEffect(() => {
    if (!error) return

    console.error('Failed to load claims', {
      status: getErrorStatus(error),
      message: error instanceof Error ? error.message : 'Unknown claims request error',
    })
  }, [error])

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: { status: string; reviewer_note?: string } }) =>
      api.updateClaim(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['claims'] })
      queryClient.invalidateQueries({ queryKey: ['reports'] })
    },
  })

  const createHandoverMutation = useMutation({
    mutationFn: (claimId: number) => api.createHandover(claimId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['claims'] })
    },
  })

  const confirmHandoverMutation = useMutation({
    mutationFn: ({ claimId, token }: { claimId: number; token: string }) => api.confirmHandover(claimId, token),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['claims'] })
      setShowHandoverModal(false)
      setHandoverToken(null)
      setCopied(false)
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

  const handleTabChange = (tab: 'my-claims' | 'review-queue') => {
    setActiveTab(tab)
    setFilters(prev => ({ ...prev, page: 1 }))
  }

  const handleCopyToken = async (token: string) => {
    await navigator.clipboard.writeText(token)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const handleStatusUpdate = (claimId: number, newStatus: ClaimStatus) => {
    updateMutation.mutate({ id: claimId, data: { status: newStatus } })
  }

  const handleHandover = (claimId: number) => {
    createHandoverMutation.mutate(claimId, {
      onSuccess: (data) => {
        setHandoverToken(data.token)
        setSelectedClaimId(claimId)
        setShowHandoverModal(true)
      },
    })
  }

  const handleConfirmHandover = () => {
    if (handoverToken && selectedClaimId) {
      confirmHandoverMutation.mutate({ claimId: selectedClaimId, token: handoverToken })
    }
  }

  const hasActiveFilters = filters.status

  const isLoadingState = (
    <div className="flex flex-col items-center justify-center h-64 py-8">
      <div className="animate-spin rounded-full h-12 w-12 border-4 border-chrome border-t-laser mb-4"></div>
      <h1 className="text-2xl font-bold text-chrome mb-2">Claims Management</h1>
      <p className="text-chrome-dark">Loading claims...</p>
    </div>
  )

  const errorState = (
    <div className="card p-8 text-center">
      <AlertTriangle className="w-12 h-12 text-laser mx-auto mb-4" />
      <h1 className="text-2xl font-bold text-chrome mb-2">Claims Management</h1>
      <h3 className="text-lg font-semibold text-chrome mb-2">Failed to load claims</h3>
      <p role="alert" className="text-chrome-dark mb-4">
        {getErrorStatus(error) ? `HTTP ${getErrorStatus(error)}: ` : ''}
        {getApiErrorMessage(
          error,
          error instanceof Error ? error.message : 'Unable to load claims. Please try again.'
        )}
      </p>
      <button
        onClick={() => queryClient.invalidateQueries({ queryKey: ['claims'] })}
        className="btn-primary"
      >
        Retry
      </button>
    </div>
  )

  if (isLoading) {
    return (
      <div className="space-y-6 animate-fade-in">
        {isLoadingState}
      </div>
    )
  }

  if (error) {
    return (
      <div className="space-y-6 animate-fade-in">
        {errorState}
      </div>
    )
  }

  const claims = data?.claims || []
  const pagination = data?.pagination || { page: 1, per_page: 10, total_pages: 0, total_items: 0, has_next: false, has_prev: false }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-chrome">Claims Management</h1>
          <p className="text-chrome-dark mt-1">Review and manage item claims</p>
        </div>
      </div>

      {/* Tabs */}
      <div className="card">
        <div className="p-5 border-b border-chrome/20">
          <div className="flex gap-2">
            <button
              onClick={() => handleTabChange('my-claims')}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200 ${
                activeTab === 'my-claims'
                  ? 'bg-laser/10 text-laser border border-laser/20'
                  : 'text-chrome-dark hover:text-chrome hover:bg-obsidian-lighter'
              }`}
            >
              My Claims
            </button>
            {isReviewerUser && (
              <button
                onClick={() => handleTabChange('review-queue')}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200 ${
                  activeTab === 'review-queue'
                    ? 'bg-laser/10 text-laser border border-laser/20'
                    : 'text-chrome-dark hover:text-chrome hover:bg-obsidian-lighter'
                }`}
              >
                Review Queue
              </button>
            )}
          </div>
        </div>

        {/* Filters */}
        <div className="p-5">
          <div className="relative flex-1 max-w-md mb-3">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-chrome-dark" />
            <input
              type="text"
              placeholder="Search claims..."
              className="input pl-10"
              defaultValue=""
              onChange={(e) => handleFilterChange('search', e.target.value || undefined)}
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

          {showFilters && (
            <div className="mt-4 pt-4 border-t border-chrome/20 animate-slide-down">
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
                    <option value="UNDER_REVIEW">Under Review</option>
                    <option value="APPROVED">Approved</option>
                    <option value="REJECTED">Rejected</option>
                    <option value="DISPUTED">Disputed</option>
                    <option value="WITHDRAWN">Withdrawn</option>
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
      </div>

      {/* Claims List */}
      <div className="card overflow-hidden">
        {claims.length === 0 ? (
          <div className="p-12 text-center">
            <PackageSearch className="w-16 h-16 text-chrome/20 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-chrome mb-2">No claims found</h3>
            <p className="text-chrome-dark mb-6">
              {hasActiveFilters ? 'Try adjusting your filters' : 'No claims have been filed yet'}
            </p>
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
                  {claims.map((claim) => {
                    const isPendingOrReview = validStatusForTab.includes(claim.status as ClaimStatus) &&
                      ['PENDING', 'UNDER_REVIEW'].includes(claim.status)
                    const isApproved = claim.status === 'APPROVED'
                    const isNotDisputedOrWithdrawn = !['DISPUTED', 'WITHDRAWN'].includes(claim.status)

                    return (
                      <tr key={claim.id} className="hover:bg-obsidian-lighter/50 transition-colors">
                        <td className="px-5 py-4">
                          <div className="flex items-start gap-3">
                            <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${claim.report?.type === 'LOST' ? 'bg-laser/10' : 'bg-green-500/10'}`}>
                              {claim.report?.type === 'LOST' ? (
                                <AlertTriangle className="w-5 h-5 text-laser" />
                              ) : (
                                <CheckCircle className="w-5 h-5 text-green-400" />
                              )}
                            </div>
                            <div className="min-w-0">
                              <Link to={`/reports/${claim.report?.id || claim.id}`} className="font-medium text-chrome hover:text-laser block truncate">
                                {claim.report?.title || 'No title'}
                              </Link>
                              <p className="text-xs text-chrome-dark truncate">{claim.claim_note || 'No note provided'}</p>
                            </div>
                          </div>
                        </td>
                        <td className="px-5 py-4 hidden md:table-cell">
                          <div>
                            {claim.report?.category?.name ? (
                              <span className={`badge px-2 py-1`} style={{
                                backgroundColor: `${claim.report?.category?.color || '#6b7280'}20`,
                                borderColor: `${claim.report?.category?.color || '#6b7280'}40`,
                                color: claim.report?.category?.color || '#6b7280'
                              }}>
                                {claim.report.category.name}
                              </span>
                            ) : (
                              <span className="badge px-2 py-1 bg-gray-500/10 border-gray-500/20 text-gray-400">Unknown</span>
                            )}
                            <p className="text-xs text-chrome-dark/60 mt-1">
                              <MapPin className="w-3 h-3 inline" />
                              {claim.report?.location?.building?.name || claim.report?.location?.name || 'Unknown location'}
                            </p>
                          </div>
                        </td>
                        <td className="px-5 py-4 hidden lg:table-cell">
                          <div className="flex items-center gap-2">
                            <div className="w-8 h-8 rounded-full bg-laser/10 flex items-center justify-center">
                              <span className="text-sm font-medium text-laser">
                                {claim.claimant?.display_name?.[0] || '?'}
                              </span>
                            </div>
                            <div className="min-w-0">
                              <p className="text-sm font-medium text-chrome truncate">
                                {claim.claimant?.display_name || 'N/A'}
                              </p>
                              <p className="text-xs text-chrome-dark truncate">
                                {claim.claimant?.email || 'N/A'}
                              </p>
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
                            {isPendingOrReview && (
                              <>
                                <button
                                  onClick={() => handleStatusUpdate(claim.id, 'UNDER_REVIEW')}
                                  disabled={updateMutation.isPending && updateMutation.variables?.id === claim.id}
                                  className="btn-ghost p-2 text-blue-400 hover:bg-blue-500/10" title="Mark Under Review"
                                >
                                  {updateMutation.isPending && updateMutation.variables?.id === claim.id ? (
                                    <Loader2 className="w-4 h-4 animate-spin" />
                                  ) : (
                                    <History className="w-4 h-4" />
                                  )}
                                </button>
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
                            {isApproved && isNotDisputedOrWithdrawn && (
                              <button
                                onClick={() => handleHandover(claim.id)}
                                disabled={createHandoverMutation.isPending}
                                className="btn-ghost p-2 text-cyan-400 hover:bg-cyan-500/10" title="Create Handover"
                              >
                                {createHandoverMutation.isPending ? (
                                  <Loader2 className="w-4 h-4 animate-spin" />
                                ) : (
                                  <Copy className="w-4 h-4" />
                                )}
                              </button>
                            )}
                            <button
                              onClick={() => handleStatusUpdate(claim.id, 'DISPUTED')}
                              disabled={updateMutation.isPending && updateMutation.variables?.id === claim.id}
                              className="btn-ghost p-2 text-purple-400 hover:bg-purple-500/10" title="Dispute"
                            >
                              {updateMutation.isPending && updateMutation.variables?.id === claim.id ? (
                                <Loader2 className="w-4 h-4 animate-spin" />
                              ) : (
                                <AlertTriangle className="w-4 h-4" />
                              )}
                            </button>
                            {claim.status === 'REJECTED' && isAdminUser && (
                              <button
                                onClick={() => handleStatusUpdate(claim.id, 'DISPUTED')}
                                disabled={updateMutation.isPending && updateMutation.variables?.id === claim.id}
                                className="btn-ghost p-2 text-purple-400 hover:bg-purple-500/10" title="Mark Disputed"
                              >
                                {updateMutation.isPending && updateMutation.variables?.id === claim.id ? (
                                  <Loader2 className="w-4 h-4 animate-spin" />
                                ) : (
                                  <AlertTriangle className="w-4 h-4" />
                                )}
                              </button>
                            )}
                            {claim.status === 'DISPUTED' && isAdminUser && (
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
                            <Link to={`/claims/${claim.id}`} className="btn-ghost p-2" title="View Details">
                              <Eye className="w-4 h-4" />
                            </Link>
                          </div>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            {pagination.total_pages > 1 && (
              <div className="p-4 border-t border-chrome/20 flex items-center justify-between">
                <p className="text-sm text-chrome-dark">
                  Showing {(pagination.page - 1) * pagination.per_page + 1} to {Math.min(pagination.page * pagination.per_page, pagination.total_items)} of {pagination.total_items} claims
                </p>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setFilters(prev => ({ ...prev, page: pagination.page - 1 }))}
                    disabled={pagination.page === 1}
                    className="btn-secondary text-sm"
                  >
                    Previous
                  </button>
                  <button
                    onClick={() => setFilters(prev => ({ ...prev, page: pagination.page + 1 }))}
                    disabled={pagination.page === pagination.total_pages}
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

      {/* Handover Modal */}
      {showHandoverModal && handoverToken && (
        <div className="fixed inset-0 bg-obsidian/80 z-50 flex items-center justify-center p-4">
          <div className="bg-obsidian-light border border-chrome/20 rounded-lg max-w-md w-full p-6">
            <h3 className="text-lg font-semibold text-chrome mb-4">Handover Token Generated</h3>
            <p className="text-chrome-dark mb-4">Share this token with the claimant to complete the handover:</p>
            <div className="flex items-center gap-2 mb-4">
              <input
                type="text"
                value={handoverToken}
                readOnly
                className="flex-1 input font-mono text-sm"
              />
              <button
                onClick={() => handleCopyToken(handoverToken)}
                className="btn-ghost p-2"
              >
                {copied ? <CopyCheck className="w-4 h-4 text-green-400" /> : <Copy className="w-4 h-4" />}
              </button>
            </div>
            {copied && (
              <p className="text-sm text-green-400 mb-4">Token copied to clipboard!</p>
            )}
            <div className="flex justify-end gap-2">
              <button
                onClick={() => {
                  setShowHandoverModal(false)
                  setHandoverToken(null)
                }}
                className="btn-ghost"
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmHandover}
                disabled={confirmHandoverMutation.isPending}
                className="btn-primary flex items-center gap-2"
              >
                {confirmHandoverMutation.isPending ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Check className="w-4 h-4" />
                )}
                Confirm Handover
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}