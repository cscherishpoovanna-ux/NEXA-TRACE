import { ReactNode } from 'react'
import { useAuthStore } from '@/store/authStore'
import { Role } from '@/utils/roles'

type RequireRoleProps = {
  children: ReactNode
  fallback?: ReactNode
  allowedRoles?: Role[]
}

export function RequireRole({ children, fallback = null, allowedRoles = [] }: RequireRoleProps) {
  const { user } = useAuthStore()
  const userRole = user?.role

  if (!userRole) {
    return fallback
  }

  const hasAccess = allowedRoles.length === 0
    ? true
    : allowedRoles.includes(userRole as Role)

  return hasAccess ? <>{children}</> : fallback
}