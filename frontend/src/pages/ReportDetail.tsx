import { useParams, Link } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '@/services/api'
import { useAuthStore } from '@/store/authStore'
import { ArrowLeft, MapPin, Calendar, Tag, User, Image, AlertTriangle, CheckCircle, Share2, Trash2, Loader2, Flag, PackageSearch, History, Archive } from 'lucide-react'
import { formatDistanceToNow, format } from 'date-fns'

interface Report {
  id: number
  type: 'LOST' | 'FOUND'
  title: string
  description: string
  category: { id: number; name: string; color: string; icon: string }
  location: { id: number; name: string; building: { id: number; name: string } }
  status: 'REPORTED' | 'ACTIVE' | 'CLAIM_REQUESTED' | 'UNDER_VERIFICATION' | 'APPROVED' | 'RETURNED' | 'REJECTED' | 'DISPUTED' | 'EXPIRED' | 'ARCHIVED'
  images: string[]
  private_details: string
  contact_preference: 'EMAIL' | 'PHONE' | 'IN_APP'
  qr_token: string
  created_at: string
  updated_at: string
  reporter: { id: number; display_name: string; email: string; phone?: string; avatar_url?: string }
  matches?: Array<{
    id: number
    matched_report: Report
    score: number
    match_type: 'RULE_BASED' | 'NLP' | 'HYBRID'
    created_at: string
  }>
}

const statusConfig: Record<string, { label: string; icon: React.ComponentType<{ className?: string }>; color: string }> = {
  REPORTED: { label: 'Reported', icon: AlertTriangle, color: 'text-orange-400 bg-orange-500/10 border-orange-500/20' },
  ACTIVE: { label: 'Active', icon: AlertTriangle, color: 'text-laser bg-laser/10 border-laser/20' },
  CLAIM_REQUESTED: { label: 'Claim Requested', icon: AlertTriangle, color: 'text-blue-400 bg-blue-500/10 border-blue-500/20' },
  UNDER_VERIFICATION: { label: 'Under Verification', icon: History, color: 'text-blue-400 bg-blue-500/10 border-blue-500/20' },
  APPROVED: { label: 'Approved', icon: CheckCircle, color: 'text-green-400 bg-green-500/10 border-green-500/20' },
  RETURNED: { label: 'Returned', icon: CheckCircle, color: 'text-green-400 bg-green-500/10 border-green-500/20' },
  REJECTED: { label: 'Rejected', icon: AlertTriangle, color: 'text-laser bg-laser/10 border-laser/20' },
  DISPUTED: { label: 'Disputed', icon: AlertTriangle, color: 'text-purple-400 bg-purple-500/10 border-purple-500/20' },
  EXPIRED: { label: 'Expired', icon: AlertTriangle, color: 'text-gray-400 bg-gray-500/10 border-gray-500/20' },
  ARCHIVED: { label: 'Archived', icon: Archive, color: 'text-chrome-dark bg-chrome/10 border-chrome/20' },
}

export function ReportDetail() {
  const { id } = useParams<{ id: string }>()
  const queryClient = useQueryClient()
  const reportId = Number(id)

  const { data: report, isLoading, error } = useQuery({
    queryKey: ['report', reportId],
    queryFn: async () => {
      const response = await api.getReport(reportId)
      return response as Report
    },
    enabled: !!reportId,
  })

  const deleteMutation = useMutation({
    mutationFn: () => api.deleteReport(reportId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['reports'] })
      window.location.href = '/reports'
    },
  })

  const claimMutation = useMutation({
    mutationFn: (note: string) => api.createClaim({ report_id: reportId, claim_note: note }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['report', reportId] })
      queryClient.invalidateQueries({ queryKey: ['claims'] })
    },
  })

  const { user } = useAuthStore()

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-4 border-chrome border-t-laser"></div>
      </div>
    )
  }

  if (error || !report) {
    return (
      <div className="card p-8 text-center">
        <AlertTriangle className="w-12 h-12 text-laser mx-auto mb-4" />
        <h3 className="text-lg font-semibold text-chrome mb-2">Report not found</h3>
        <p className="text-chrome-dark mb-4">The report you're looking for doesn't exist or has been removed.</p>
        <Link to="/reports" className="btn-primary inline-flex">
          <ArrowLeft className="w-4 h-4" />
          Back to Reports
        </Link>
      </div>
    )
  }

  const canClaim = report.type === 'FOUND' && ['REPORTED', 'ACTIVE', 'CLAIM_REQUESTED'].includes(report.status)
  const isOwner = user && report.reporter.id === user.id
  const isAdminOrModerator = user && ['ADMIN', 'MODERATOR', 'SUPERADMIN'].includes(user.role)
  const canEdit = isOwner || isAdminOrModerator
  const canDelete = isAdminOrModerator

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-4">
          <Link to="/reports" className="btn-ghost p-2">
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <div className="flex items-center gap-3">
              <span className={`badge ${report.type === 'LOST' ? 'badge-laser' : 'badge-green'} text-sm`}>
                {report.type}
              </span>
              <span className={`badge flex items-center gap-1.5 ${statusConfig[report.status]?.color || 'badge-gray'}`}>
                {(() => {
                  const Icon = statusConfig[report.status]?.icon;
                  return Icon ? <Icon className="w-3 h-3" /> : null;
                })()}
                {statusConfig[report.status]?.label || report.status}
              </span>
            </div>
            <h1 className="text-2xl font-bold text-chrome mt-2">{report.title}</h1>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {canEdit && <Link to={`/reports/${reportId}/edit`} className="btn-secondary">Edit</Link>}
          {canDelete && (
            <button
              onClick={() => {
                if (confirm('Are you sure you want to delete this report? This action cannot be undone.')) {
                  deleteMutation.mutate()
                }
              }}
              disabled={deleteMutation.isPending}
              className="btn-danger"
            >
              {deleteMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Trash2 className="w-4 h-4" />}
            </button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main Content */}
        <div className="lg:col-span-2 space-y-6">
          {/* Images */}
          {report.images.length > 0 && (
            <div className="card">
              <div className="p-5 border-b border-chrome/20">
                <h2 className="text-lg font-semibold text-chrome">Images</h2>
              </div>
              <div className="p-5">
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                  {report.images.map((image, index) => (
                    <div key={index} className="relative aspect-square rounded-xl overflow-hidden bg-obsidian-lighter">
                      <img
                        src={image}
                        alt={`${report.title} - Image ${index + 1}`}
                        className="w-full h-full object-cover hover:scale-105 transition-transform duration-300"
                      />
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Description */}
          <div className="card">
            <div className="p-5 border-b border-chrome/20">
              <h2 className="text-lg font-semibold text-chrome">Description</h2>
            </div>
            <div className="p-5">
              <p className="text-chrome whitespace-pre-wrap">{report.description}</p>
            </div>
          </div>

          {/* Details Grid */}
          <div className="card">
            <div className="p-5 border-b border-chrome/20">
              <h2 className="text-lg font-semibold text-chrome">Details</h2>
            </div>
            <div className="p-5 grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="flex items-start gap-3">
                <Tag className="w-5 h-5 text-chrome-dark mt-0.5 flex-shrink-0" />
                <div>
                  <p className="text-xs font-medium text-chrome-dark uppercase tracking-wider">Category</p>
                  <span className={`badge px-2 py-1`} style={{ backgroundColor: `${report.category.color}20`, borderColor: `${report.category.color}40`, color: report.category.color }}>
                    {report.category.name}
                  </span>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <MapPin className="w-5 h-5 text-chrome-dark mt-0.5 flex-shrink-0" />
                <div>
                  <p className="text-xs font-medium text-chrome-dark uppercase tracking-wider">Location</p>
                  <p className="text-chrome">{report.location.building.name} - {report.location.name}</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Calendar className="w-5 h-5 text-chrome-dark mt-0.5 flex-shrink-0" />
                <div>
                  <p className="text-xs font-medium text-chrome-dark uppercase tracking-wider">Reported</p>
                  <p className="text-chrome">{format(new Date(report.created_at), 'MMM d, yyyy \'at\' h:mm a')}</p>
                  <p className="text-xs text-chrome-dark/60">{formatDistanceToNow(new Date(report.created_at), { addSuffix: true })}</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <User className="w-5 h-5 text-chrome-dark mt-0.5 flex-shrink-0" />
                <div>
                  <p className="text-xs font-medium text-chrome-dark uppercase tracking-wider">Reporter</p>
                  <p className="text-chrome">{report.reporter.display_name}</p>
                  <p className="text-xs text-chrome-dark/60">{report.reporter.email}</p>
                </div>
              </div>
            </div>
          </div>

          {/* Private Details (if accessible) */}
          {report.private_details && (
            <div className="card border-laser/30">
              <div className="p-5 border-b border-chrome/20 flex items-center gap-2">
                <Flag className="w-5 h-5 text-laser" />
                <h2 className="text-lg font-semibold text-chrome">Private Details</h2>
                <span className="badge badge-laser">Sensitive</span>
              </div>
              <div className="p-5">
                <p className="text-chrome whitespace-pre-wrap">{report.private_details}</p>
              </div>
            </div>
          )}

          {/* Matches */}
          {report.matches && report.matches.length > 0 && (
            <div className="card">
              <div className="p-5 border-b border-chrome/20">
                <h2 className="text-lg font-semibold text-chrome flex items-center gap-2">
                  <PackageSearch className="w-5 h-5 text-yellow-400" />
                  Potential Matches ({report.matches.length})
                </h2>
              </div>
              <div className="p-5">
                <div className="space-y-4">
                  {report.matches.map((match) => (
                    <div key={match.id} className="card-hover p-4">
                      <div className="flex items-start justify-between gap-4">
                        <div className="flex-1 min-w-0">
                          <Link to={`/reports/${match.matched_report.id}`} className="font-medium text-chrome hover:text-laser block mb-1">
                            {match.matched_report.title}
                          </Link>
                          <p className="text-sm text-chrome-dark line-clamp-2">{match.matched_report.description}</p>
                          <div className="flex items-center gap-4 mt-2 text-xs text-chrome-dark">
                            <span className="flex items-center gap-1">
                              <Tag className="w-3 h-3" />
                              {match.matched_report.category.name}
                            </span>
                            <span className="flex items-center gap-1">
                              <MapPin className="w-3 h-3" />
                              {match.matched_report.location.building.name}
                            </span>
                            <span className={`badge ${statusConfig[match.matched_report.status]?.color || 'badge-gray'}`}>
                              {statusConfig[match.matched_report.status]?.label || match.matched_report.status}
                            </span>
                          </div>
                        </div>
                        <div className="flex flex-col items-end gap-2 flex-shrink-0">
                          <div className="text-2xl font-bold text-yellow-400">{match.score}%</div>
                          <span className="badge badge-yellow text-xs">{match.match_type}</span>
                          <Link to={`/reports/${match.matched_report.id}`} className="btn-secondary text-sm">
                            View Details
                          </Link>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Reporter Card */}
          <div className="card">
            <div className="p-5">
              <div className="flex items-center gap-3">
                <div className="w-12 h-12 rounded-full bg-laser/10 flex items-center justify-center">
                  {report.reporter.avatar_url ? (
                    <img src={report.reporter.avatar_url} alt={report.reporter.display_name} className="w-12 h-12 rounded-full" />
                  ) : (
                    <span className="text-xl font-bold text-laser">{report.reporter.display_name[0]}</span>
                  )}
                </div>
                <div className="flex-1 min-w-0">
                  <p className="font-semibold text-chrome truncate">{report.reporter.display_name}</p>
                  <p className="text-sm text-chrome-dark truncate">{report.reporter.email}</p>
                </div>
              </div>
              {report.reporter.phone && (
                <div className="mt-3 pt-3 border-t border-chrome/20 flex items-center gap-2 text-sm text-chrome-dark">
                  <span className="w-5 h-5 text-chrome-dark/50">📞</span>
                  <span>{report.reporter.phone}</span>
                </div>
              )}
            </div>
          </div>

          {/* Actions */}
          <div className="card">
            <div className="p-5 border-b border-chrome/20">
              <h3 className="font-semibold text-chrome">Actions</h3>
            </div>
            <div className="p-5 space-y-3">
              {canClaim && (
                <button
                  onClick={() => {
                    const note = prompt('Add a note for your claim (optional):')
                    if (note !== null) {
                      claimMutation.mutate(note)
                    }
                  }}
                  disabled={claimMutation.isPending}
                  className="btn-primary w-full"
                >
                  {claimMutation.isPending ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Filing Claim...
                    </>
                  ) : (
                    <>
                      <PackageSearch className="w-4 h-4" />
                      Claim This Item
                    </>
                  )}
                </button>
              )}
              <Link to={`/reports/${reportId}/qr`} className="btn-secondary w-full flex items-center justify-center gap-2">
                <Image className="w-4 h-4" />
                View QR Code
              </Link>
              <button className="btn-ghost w-full flex items-center justify-center gap-2">
                <Share2 className="w-4 h-4" />
                Share Report
              </button>
              <button className="btn-ghost w-full flex items-center justify-center gap-2 text-laser hover:bg-laser/5">
                <Flag className="w-4 h-4" />
                Report Issue
              </button>
            </div>
          </div>

          {/* Contact Preference */}
          <div className="card">
            <div className="p-5 border-b border-chrome/20">
              <h3 className="font-semibold text-chrome">Contact Preference</h3>
            </div>
            <div className="p-5">
              <span className="badge badge-chrome">{report.contact_preference.replace('_', ' ')}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}