/**
 * E2E Test Configuration and Credentials
 * These values must match backend/scripts/e2e_setup.py
 */

export const E2E_ADMIN_EMAIL = process.env.E2E_ADMIN_EMAIL || 'admin@nexatrace.test'
export const E2E_ADMIN_PASSWORD = process.env.E2E_ADMIN_PASSWORD || 'DemoPass123!'
export const E2E_STUDENT_A_EMAIL = 'student_a@test.com'
export const E2E_STUDENT_A_PASSWORD = process.env.E2E_STUDENT_A_PASSWORD || 'StudentA123!'
export const E2E_STUDENT_B_EMAIL = 'student_b@test.com'
export const E2E_STUDENT_B_PASSWORD = process.env.E2E_STUDENT_B_PASSWORD || 'StudentB123!'

export const BASE_URL = 'http://localhost:5175'

export interface E2ECredentials {
  admin: {
    email: string
    password: string
  }
  studentA: {
    email: string
    password: string
  }
  studentB: {
    email: string
    password: string
  }
}