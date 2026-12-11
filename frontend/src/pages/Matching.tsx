import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { api } from '@/services/api'
import { Search, Filter, PackageSearch, AlertTriangle, CheckCircle, ArrowLeft, Zap, Brain, Scale } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'

interface Match {
  id: number
  score: number
  match_type: 'RULE_BASED' | 'NLP' | 'HYBRID'
  created_at: string
  lost_report: {
    id: number
    title: string
    description: string
    category: { name: string; color: string }
    location: { name: string; building: { name: string } }
    images: string[]
    reporter: { id: number; display_name: string; email: string }
  }
  found_report: {
    id: number
    title: string
    description: string
    category: { name: string; color: string }
    location: { name: string; building: { name: string } }
    images: string[]
    reporter: { id: number; display_name: string; email: string }
  }
}

interface MatchesResponse {
  matches: Match[]
  total: number
  page: number
  per_page: number
  total_pages: number
}

interface MatchFilters {
  min_score?: number
  match_type?: string
  page?: number
  per_page?: number
  sort_by?: string
  sort_order?: 'asc' | 'desc'
}

const matchTypeConfig: Record<string, { label: string; icon: React.ComponentType<{ className?: string }>; color: string; bgColor: string }> = {
  RULE_BASED: { label: 'Rule-Based', icon: Scale, color: 'text-blue-400', bgColor: 'bg-blue-500/10 border-blue-500/20' },
  NLP: { label: 'NLP', icon: Brain, color: 'text-purple-400', bgColor: 'bg-purple-500/10 border-purple-500/20' },
  HYBRID: { label: 'Hybrid', icon: Zap, color: 'text-yellow-400', bgColor: 'bg-yellow-500/10 border-yellow-500/20' },
}

export function Matching() {
  const navigate = useNavigate()
  const [filters, setFilters] = useState<MatchFilters>({
    page: 1,
    per_page: 10,
    sort_by: 'score',
    sort_order: 'desc',
  })
  const [searchTerm, setSearchTerm] = useState('')
  const [showFilters, setShowFilters] = useState(false)
  const queryClient = useQueryClient()

  const { data, isLoading, error } = useQuery({
    queryKey: ['matches', filters, searchTerm],
    queryFn: async () => {
      const params = new URLSearchParams()
      Object.entries(filters).forEach(([key, value]) => {
        if (value !== undefined && value !== '') {
          params.append(key, String(value))
        }
      })
      if (searchTerm) {
        params.append('search', searchTerm)
      }
      const response = await api.getMatches(Object.fromEntries(params))
      return response as MatchesResponse
    },
  })

  const runMatchingMutation = useMutation({
    mutationFn: () => api.runMatching(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['matches'] })
      queryClient.invalidateQueries({ queryKey: ['reports'] })
      queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })
    },
  })

  const handleFilterChange = (key: keyof MatchFilters, value: string | number | undefined) => {
    setFilters(prev => ({ ...prev, [key]: value, page: 1 }))
  }

  const clearFilters = () => {
    setFilters({
      page: 1,
      per_page: 10,
      sort_by: 'score',
      sort_order: 'desc',
    })
  }

  const hasActiveFilters = filters.min_score || filters.match_type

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
        <h3 className="text-lg font-semibold text-chrome mb-2">Failed to load matches</h3>
        <p className="text-chrome-dark mb-4">Please try again later.</p>
        <button
          onClick={() => queryClient.invalidateQueries({ queryKey: ['matches'] })}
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
          <h1 className="text-2xl font-bold text-chrome">AI Matching Engine</h1>
          <p className="text-chrome-dark mt-1">Review potential matches between lost and found items</p>
        </div>
        <button
          onClick={() => runMatchingMutation.mutate()}
          disabled={runMatchingMutation.isPending}
          className="btn-primary flex items-center gap-2"
        >
          <Zap className="w-4 h-4" />
          {runMatchingMutation.isPending ? 'Running...' : 'Run Matching'}
        </button>
      </div>

      {/* Info Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="card p-5 flex items-center gap-4">
          <div className="p-3 rounded-xl bg-blue-500/10 border border-blue-500/20">
            <Scale className="w-6 h-6 text-blue-400" />
          </div>
          <div>
            <p className="text-sm font-medium text-chrome-dark">Rule-Based</p>
            <p className="text-lg font-bold text-blue-400">TF-IDF + Fuzzy</p>
            <p className="text-xs text-chrome-dark/60">Text similarity scoring</p>
          </div>
        </div>
        <div className="card p-5 flex items-center gap-4">
          <div className="p-3 rounded-xl bg-purple-500/10 border border-purple-500/20">
            <Brain className="w-6 h-6 text-purple-400" />
          </div>
          <div>
            <p className="text-sm font-medium text-chrome-dark">NLP</p>
            <p className="text-lg font-bold text-purple-400">Sentence Transformers</p>
            <p className="text-xs text-chrome-dark/60">Semantic understanding</p>
          </div>
        </div>
        <div className="card p-5 flex items-center gap-4">
          <div className="p-3 rounded-xl bg-yellow-500/10 border border-yellow-500/20">
            <Zap className="w-6 h-6 text-yellow-400" />
          </div>
          <div>
            <p className="text-sm font-medium text-chrome-dark">Hybrid</p>
            <p className="text-lg font-bold text-yellow-400">50:50 Weighted</p>
            <p className="text-xs text-chrome-dark/60">Combined confidence</p>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="card">
        <div className="p-5 border-b border-chrome/20 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-chrome-dark" />
            <input
              type="text"
              placeholder="Search matches..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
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
            <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
              <div>
                <label className="label">Min Score</label>
                <select
                  value={filters.min_score || ''}
                  onChange={(e) => handleFilterChange('min_score', e.target.value ? Number(e.target.value) : undefined)}
                  className="input"
                >
                  <option value="">All Scores</option>
                  <option value="90">90%+</option>
                  <option value="80">80%+</option>
                  <option value="70">70%+</option>
                  <option value="60">60%+</option>
                  <option value="50">50%+</option>
                </select>
              </div>
              <div>
                <label className="label">Match Type</label>
                <select
                  value={filters.match_type || ''}
                  onChange={(e) => handleFilterChange('match_type', e.target.value || undefined)}
                  className="input"
                >
                  <option value="">All Types</option>
                  <option value="RULE_BASED">Rule-Based</option>
                  <option value="NLP">NLP</option>
                  <option value="HYBRID">Hybrid</option>
                </select>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Matches List */}
      <div className="card overflow-hidden">
        {data?.matches.length === 0 ? (
          <div className="p-12 text-center">
            <PackageSearch className="w-16 h-16 text-chrome/20 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-chrome mb-2">No matches found</h3>
            <p className="text-chrome-dark mb-6">{hasActiveFilters ? 'Try adjusting your filters' : 'Run matching to find potential matches'}</p>
            <button
              onClick={() => runMatchingMutation.mutate()}
              disabled={runMatchingMutation.isPending}
              className="btn-primary"
            >
              {runMatchingMutation.isPending ? 'Running...' : 'Run Matching'}
            </button>
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-chrome/20 bg-obsidian-lighter/50">
                    <th className="px-5 py-3 text-left text-xs font-semibold text-chrome-dark uppercase tracking-wider">Score</th>
                    <th className="px-5 py-3 text-left text-xs font-semibold text-chrome-dark uppercase tracking-wider">Type</th>
                    <th className="px-5 py-3 text-left text-xs font-semibold text-chrome-dark uppercase tracking-wider">Lost Item</th>
                    <th className="px-5 py-3 text-left text-xs font-semibold text-chrome-dark uppercase tracking-wider hidden md:table-cell">Found Item</th>
                    <th className="px-5 py-3 text-left text-xs font-semibold text-chrome-dark uppercase tracking-wider hidden lg:table-cell">Location</th>
                    <th className="px-5 py-3 text-left text-xs font-semibold text-chrome-dark uppercase tracking-wider hidden sm:table-cell">Date</th>
                    <th className="px-5 py-3 text-right text-xs font-semibold text-chrome-dark uppercase tracking-wider">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-chrome/10">
                  {data?.matches.map((match) => (
                    <tr key={match.id} className="hover:bg-obsidian-lighter/50 transition-colors">
                      <td className="px-5 py-4">
                        <div className="text-2xl font-bold text-yellow-400">{match.score}%</div>
                      </td>
                      <td className="px-5 py-4">
                        <span className={`badge flex items-center gap-1.5 ${matchTypeConfig[match.match_type]?.bgColor} ${matchTypeConfig[match.match_type]?.color} border`}>
                          {(() => {
                            const Icon = matchTypeConfig[match.match_type]?.icon;
                            return Icon ? <Icon className="w-3 h-3" /> : null;
                          })()}
                          {matchTypeConfig[match.match_type]?.label || match.match_type}
                        </span>
                      </td>
                      <td className="px-5 py-4">
                        <div>
                          <p className="font-medium text-chrome truncate max-w-xs">{match.lost_report.title}</p>
                          <p className="text-xs text-chrome-dark truncate max-w-xs">{match.lost_report.description}</p>
                          <span className={`badge px-2 py-1`} style={{ backgroundColor: `${match.lost_report.category.color}20`, borderColor: `${match.lost_report.category.color}40`, color: match.lost_report.category.color }}>
                            {match.lost_report.category.name}
                          </span>
                        </div>
                      </td>
                      <td className="px-5 py-4 hidden md:table-cell">
                        <div>
                          <p className="font-medium text-chrome truncate max-w-xs">{match.found_report.title}</p>
                          <p className="text-xs text-chrome-dark truncate max-w-xs">{match.found_report.description}</p>
                          <span className={`badge px-2 py-1`} style={{ backgroundColor: `${match.found_report.category.color}20`, borderColor: `${match.found_report.category.color}40`, color: match.found_report.category.color }}>
                            {match.found_report.category.name}
                          </span>
                        </div>
                      </td>
                      <td className="px-5 py-4 hidden lg:table-cell">
                        <div className="text-sm text-chrome-dark">
                          {match.lost_report.location.building.name}
                        </div>
                      </td>
                      <td className="px-5 py-4 hidden sm:table-cell">
                        <time className="text-sm text-chrome-dark" dateTime={match.created_at}>
                          {formatDistanceToNow(new Date(match.created_at), { addSuffix: true })}
                        </time>
                      </td>
                      <td className="px-5 py-4 text-right">
                        <div className="flex items-center justify-end gap-1">
                          <button
                            className="btn-ghost p-2"
                            title="View Lost Item"
                            onClick={() => navigate(`/reports/${match.lost_report.id}`)}
                          >
                            <ArrowLeft className="w-4 h-4" />
                          </button>
                          <button
                            className="btn-ghost p-2"
                            title="View Found Item"
                            onClick={() => navigate(`/reports/${match.found_report.id}`)}
                          >
                            <CheckCircle className="w-4 h-4" />
                          </button>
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
                  Showing {(data.page - 1) * data.per_page + 1} to {Math.min(data.page * data.per_page, data.total)} of {data.total} matches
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