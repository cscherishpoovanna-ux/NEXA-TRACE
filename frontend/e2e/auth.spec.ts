import { test, expect } from '@playwright/test'
import { E2E_ADMIN_EMAIL, E2E_ADMIN_PASSWORD, E2E_STUDENT_A_EMAIL, E2E_STUDENT_A_PASSWORD, BASE_URL } from './config'

test.describe('Authentication Flow', () => {
  async function logout(page: import('@playwright/test').Page) {
    await page.goto(`${BASE_URL}/logout`)
    await page.context().clearCookies()
    await page.evaluate(() => { localStorage.removeItem('nexa-trace-auth') })
  }

  test.beforeEach(async ({ page }) => {
    // Clear auth state from previous tests - use logout function pattern
    await logout(page)
  })

  test('Student sign in sees Dashboard/Reports/Claims, does NOT see Pending Registrations/Settings', async ({ page }) => {
    await page.goto(`${BASE_URL}/login`)
    await page.fill('#email', E2E_STUDENT_A_EMAIL)
    await page.fill('#password', E2E_STUDENT_A_PASSWORD)
    await page.click('button:has-text("Sign In")')
    await page.waitForURL('**/dashboard')

    // Verify student sees expected navigation items
    await expect(page.locator('text=Dashboard')).toBeVisible()
    await expect(page.locator('text=Reports')).toBeVisible()
    await expect(page.locator('text=Claims')).toBeVisible()

    // Student should NOT see admin-only items
    await expect(page.locator('text=Pending Registrations')).toBeHidden()
    await expect(page.locator('text=Settings')).toBeHidden()
  })

  test('Admin sign in sees Pending Registrations and Settings', async ({ page }) => {
    await page.goto(`${BASE_URL}/login`)
    await page.fill('#email', E2E_ADMIN_EMAIL)
    await page.fill('#password', E2E_ADMIN_PASSWORD)
    await page.click('button:has-text("Sign In")')
    await page.waitForURL('**/dashboard')

    // Admin should see all navigation items including admin-only ones
    await expect(page.locator('text=Dashboard')).toBeVisible()
    await expect(page.locator('text=Reports')).toBeVisible()
    await expect(page.locator('text=Claims')).toBeVisible()
    await expect(page.locator('text=Pending Registrations')).toBeVisible()
    await expect(page.locator('text=Settings')).toBeVisible()
  })

  test('Wrong password is rejected - stays on /login, shows alert', async ({ page }) => {
    await page.goto(`${BASE_URL}/login`)
    await page.fill('#email', E2E_STUDENT_A_EMAIL)
    await page.fill('#password', 'WrongPassword123!')
    await page.click('button:has-text("Sign In")')

    // Should stay on login page
    await expect(page).toHaveURL(/\/login/)

    // Should show an error message (styled like an alert)
    await expect(page.locator('[style*="bg-laser/10"], .text-laser')).toBeVisible({ timeout: 10000 })
  })

  test('Unknown email is rejected - stays on /login, shows alert', async ({ page }) => {
    await page.goto(`${BASE_URL}/login`)
    await page.fill('#email', 'unknown@test.com')
    await page.fill('#password', 'SomePassword123!')
    await page.click('button:has-text("Sign In")')

    // Should stay on login page
    await expect(page).toHaveURL(/\/login/)

    // Should show an error message (styled like an alert)
    await expect(page.locator('[style*="bg-laser/10"], .text-laser')).toBeVisible({ timeout: 10000 })
  })

  test('Unauthenticated redirect from /dashboard -> /login', async ({ page }) => {
    // Don't clear auth - we want to test unauthenticated redirect
    // Navigate directly to dashboard
    await page.goto(`${BASE_URL}/dashboard`)

    // Should redirect to login
    await page.waitForURL('**/login', { timeout: 10000 })
    await expect(page.locator('text=Sign In')).toBeVisible()
  })

  test('Student redirect from /admin/registrations -> /dashboard', async ({ page }) => {
    // Log in as student
    await page.goto(`${BASE_URL}/login`)
    await page.fill('#email', E2E_STUDENT_A_EMAIL)
    await page.fill('#password', E2E_STUDENT_A_PASSWORD)
    await page.click('button:has-text("Sign In")')
    await page.waitForURL('**/dashboard')

    // Try to access admin page as student
    await page.goto(`${BASE_URL}/admin/registrations`)
    await page.waitForURL('**/dashboard', { timeout: 10000 })
  })

  test('Student redirect from /settings -> /dashboard', async ({ page }) => {
    // Log in as student
    await page.goto(`${BASE_URL}/login`)
    await page.fill('#email', E2E_STUDENT_A_EMAIL)
    await page.fill('#password', E2E_STUDENT_A_PASSWORD)
    await page.click('button:has-text("Sign In")')
    await page.waitForURL('**/dashboard')

    // Try to access settings as student
    await page.goto(`${BASE_URL}/settings`)
    await page.waitForURL('**/dashboard', { timeout: 10000 })
  })

  test('Session survives page reload', async ({ page }) => {
    // Log in as student
    await page.goto(`${BASE_URL}/login`)
    await page.fill('#email', E2E_STUDENT_A_EMAIL)
    await page.fill('#password', E2E_STUDENT_A_PASSWORD)
    await page.click('button:has-text("Sign In")')
    await page.waitForURL('**/dashboard')

    // Verify we're on dashboard with welcome message
    await expect(page.locator('h1:has-text("Welcome back")')).toBeVisible()

    // Reload the page
    await page.reload()

    // Session should persist - still on dashboard
    await expect(page).toHaveURL(/\/dashboard/)
    await expect(page.locator('h1:has-text("Welcome back")')).toBeVisible()
  })

  test('Sign out works correctly', async ({ page }) => {
    // Log in
    await page.goto(`${BASE_URL}/login`)
    await page.fill('#email', E2E_STUDENT_A_EMAIL)
    await page.fill('#password', E2E_STUDENT_A_PASSWORD)
    await page.click('button:has-text("Sign In")')
    await page.waitForURL('**/dashboard')

    // Click sign out via navigation or button
    const logoutLink = page.locator('a:has-text("Logout"), button:has-text("Logout")')
    if (await logoutLink.isVisible({ timeout: 5000 })) {
      await logoutLink.click()
    } else {
      // Try in navigation menu or user dropdown
      const menuBtn = page.locator('button[aria-label="menu"], .user-menu, .nav-user').first()
      if (await menuBtn.isVisible({ timeout: 5000 })) {
        await menuBtn.click()
        const signOutBtn = page.locator('button:has-text("Logout"), a:has-text("Logout")')
        await signOutBtn.click()
      }
    }

    // Should be on login page after logout
    await page.waitForURL('**/login', { timeout: 10000 })
    await expect(page.locator('text=Sign In')).toBeVisible()
  })
})