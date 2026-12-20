import { describe, it, expect } from 'vitest'
import { isAdmin, isReviewer, Role } from '../roles'

describe('roles utils', () => {
  describe('isAdmin', () => {
    it('returns true for ADMIN role', () => {
      expect(isAdmin('ADMIN')).toBe(true)
    })

    it('returns true for SUPERADMIN role', () => {
      expect(isAdmin('SUPERADMIN')).toBe(true)
    })

    it('returns false for STUDENT role', () => {
      expect(isAdmin('STUDENT')).toBe(false)
    })

    it('returns false for STAFF role', () => {
      expect(isAdmin('STAFF')).toBe(false)
    })

    it('returns false for MODERATOR role', () => {
      expect(isAdmin('MODERATOR')).toBe(false)
    })

    it('returns false for null', () => {
      expect(isAdmin(null)).toBe(false)
    })

    it('returns false for undefined', () => {
      expect(isAdmin(undefined)).toBe(false)
    })

    it('returns false for empty string', () => {
      expect(isAdmin('')).toBe(false)
    })

    it('returns false for unknown role', () => {
      expect(isAdmin('UNKNOWN' as Role)).toBe(false)
    })
  })

  describe('isReviewer', () => {
    it('returns true for MODERATOR role', () => {
      expect(isReviewer('MODERATOR')).toBe(true)
    })

    it('returns true for ADMIN role', () => {
      expect(isReviewer('ADMIN')).toBe(true)
    })

    it('returns true for SUPERADMIN role', () => {
      expect(isReviewer('SUPERADMIN')).toBe(true)
    })

    it('returns false for STUDENT role', () => {
      expect(isReviewer('STUDENT')).toBe(false)
    })

    it('returns false for STAFF role', () => {
      expect(isReviewer('STAFF')).toBe(false)
    })

    it('returns false for null', () => {
      expect(isReviewer(null)).toBe(false)
    })

    it('returns false for undefined', () => {
      expect(isReviewer(undefined)).toBe(false)
    })
  })
})