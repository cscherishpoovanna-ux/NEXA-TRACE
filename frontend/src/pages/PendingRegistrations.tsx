import axios from 'axios'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { AlertCircle, CheckCircle, Clock, Loader2, UserCheck } from 'lucide-react'
import { isAdmin } from '@/utils/roles'
import { Navigate } from 'react-router-dom'
import { api } from '@/services/api'
import { useAuthStore } from '@/store/authStore'

function getErrorMessage(error: unknown, fallback: string) {
  if (axios.isAxiosError<{ message?: string }>(error)) {
    return error.response?.data?.message || fallback
  }
  return fallback
}

export function PendingRegistrations() {
  const user = useAuthStore((state) => state.user)
  const queryClient = useQueryClient()
  const isAdminUser = isAdmin(user?.role)

  const registrationsQuery = useQuery({
    queryKey: ['pendingRegistrations'],
    queryFn: () => api.getPendingRegistrations(),
    enabled: isAdminUser,
  })

  const approvalMutation = useMutation({
    mutationFn: (userId: number) => api.approveRegistration(userId),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['pendingRegistrations'] })
    },
  })

  if (!isAdminUser) {
    return <Navigate to="/dashboard" replace />
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-chrome">Pending Registrations</h1>
        <p className="text-chrome-dark mt-1">
          Review and approve new accounts before they can sign in.
        </p>
      </div>

      {approvalMutation.isSuccess && (
        <div role="status" className="flex items-center gap-3 p-4 rounded-lg bg-green-500/10 border border-green-500/30 text-green-400">
          <CheckCircle className="w-5 h-5 flex-shrink-0" />
          <span>{approvalMutation.data.message}</span>
        </div>
      )}

      {approvalMutation.isError && (
        <div role="alert" className="flex items-center gap-3 p-4 rounded-lg bg-laser/10 border border-laser/30 text-laser">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <span>{getErrorMessage(approvalMutation.error, 'Approval failed. Please try again.')}</span>
        </div>
      )}

      <section className="card">
        <div className="p-5 border-b border-chrome/20 flex items-center gap-3">
          <Clock className="w-5 h-5 text-yellow-400" />
          <h2 className="text-lg font-semibold text-chrome">Awaiting review</h2>
        </div>

        {registrationsQuery.isPending && (
          <div className="p-8 flex justify-center" role="status" aria-label="Loading registrations">
            <Loader2 className="w-8 h-8 animate-spin text-laser" />
          </div>
        )}

        {registrationsQuery.isError && (
          <div role="alert" className="p-6 text-center">
            <p className="text-laser">
              {getErrorMessage(registrationsQuery.error, 'Could not load pending registrations.')}
            </p>
            <button onClick={() => registrationsQuery.refetch()} className="btn-secondary mt-4">
              Retry
            </button>
          </div>
        )}

        {registrationsQuery.isSuccess && registrationsQuery.data.length === 0 && (
          <p className="p-8 text-center text-chrome-dark">There are no pending registrations.</p>
        )}

        {registrationsQuery.isSuccess && registrationsQuery.data.length > 0 && (
          <ul className="divide-y divide-chrome/10">
            {registrationsQuery.data.map((registration) => (
              <li key={registration.id} className="p-5 flex flex-col sm:flex-row sm:items-center gap-4">
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-chrome">{registration.display_name}</p>
                  <p className="text-sm text-chrome-dark break-all">{registration.email}</p>
                  <p className="text-xs text-chrome-dark/70 mt-1">
                    {[registration.role, registration.department, registration.usn]
                      .filter(Boolean)
                      .join(' · ')}
                    {registration.created_at && ` · Submitted ${new Date(registration.created_at).toLocaleDateString()}`}
                  </p>
                </div>
                <button
                  type="button"
                  className="btn-primary flex items-center justify-center gap-2"
                  disabled={approvalMutation.isPending}
                  onClick={() => approvalMutation.mutate(registration.id)}
                >
                  {approvalMutation.isPending && approvalMutation.variables === registration.id ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <UserCheck className="w-4 h-4" />
                  )}
                  {approvalMutation.isPending && approvalMutation.variables === registration.id
                    ? 'Approving...'
                    : 'Approve'}
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
