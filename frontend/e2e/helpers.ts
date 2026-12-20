import { Page, expect, APIRequestContext } from '@playwright/test'
import { E2E_ADMIN_EMAIL, E2E_ADMIN_PASSWORD, E2E_STUDENT_A_EMAIL, E2E_STUDENT_A_PASSWORD, E2E_STUDENT_B_EMAIL, E2E_STUDENT_B_PASSWORD } from './config'

export async function loginAs(page: Page, email: string, password: string) {
  await page.goto('/login')
  await page.fill('#email', email)
  await page.fill('#password', password)
  await page.click('button:has-text("Sign In")')
  await expect(page).toHaveURL(/\/dashboard/)
  await expect(page.locator('h1:has-text("Welcome back")')).toBeVisible()
}

export async function apiLogin(request: APIRequestContext, email: string, password: string): Promise<string> {
  const response = await request.post('/api/v1/auth/login', {
    data: { email, password }
  })
  const body = await response.json()
  return body.csrf_token
}

export async function apiPost(request: APIRequestContext, path: string, body: Record<string, unknown>, csrf: string) {
  return request.post(path, {
    data: body,
    headers: { 'X-CSRF-Token': csrf }
  })
}

export async function selectOptionByLabelOrFirst(page: Page, selector: string, label?: string) {
  await expect(page.locator(selector + ' option')).not.toHaveCount(1, { timeout: 15000 })
  if (label) {
    await page.selectOption(selector, { label })
  } else {
    await page.selectOption(selector, { index: 1 })
  }
}

export async function seedFoundReportAndClaim(request: APIRequestContext, csrfToken: string) {
  const categoriesRes = await request.get('/api/v1/categories')
  const categories = await categoriesRes.json() as Array<{ id: number }>

  const locationsRes = await request.get('/api/v1/locations')
  const locations = await locationsRes.json() as Array<{ id: number }>

  const foundReport = await apiPost(request, '/api/v1/reports', {
    type: 'FOUND',
    title: 'Test Found Item',
    description: 'Found item for testing',
    category_id: categories[0].id,
    location_id: locations[0].id,
    contact_preference: 'IN_APP'
  }, csrfToken)

  const reportId = (await foundReport.json() as { id: number }).id

  await apiPost(request, `/api/v1/reports/${reportId}/claim`, {}, csrfToken)

  return reportId
}

export async function logout(page: Page) {
  await page.context().clearCookies()
  await page.evaluate(() => { localStorage.removeItem('nexa-trace-auth') })
}

export const creds = {
  admin: { email: E2E_ADMIN_EMAIL, password: E2E_ADMIN_PASSWORD },
  studentA: { email: E2E_STUDENT_A_EMAIL, password: E2E_STUDENT_A_PASSWORD },
  studentB: { email: E2E_STUDENT_B_EMAIL, password: E2E_STUDENT_B_PASSWORD }
}