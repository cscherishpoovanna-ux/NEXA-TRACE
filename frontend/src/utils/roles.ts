export type Role = 'STUDENT' | 'STAFF' | 'MODERATOR' | 'ADMIN' | 'SUPERADMIN'

export function isAdmin(role?: string | null): boolean {
  return role === 'ADMIN' || role === 'SUPERADMIN'
}

export function isReviewer(role?: string | null): boolean {
  return role === 'MODERATOR' || isAdmin(role)
}