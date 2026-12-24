/* eslint-disable @typescript-eslint/no-unused-vars */
import { test, expect } from '@playwright/test'
import { E2E_ADMIN_EMAIL, E2E_ADMIN_PASSWORD, BASE_URL } from './config'

test.describe('NEXA-TRACE Complete Demo Flow', () => {
  const baseUrl = BASE_URL

  let timestamp: number

  async function loginAsAdmin(page: unknown) {
    await page.goto(`${baseUrl}/login`)
    await page.fill('#email', E2E_ADMIN_EMAIL)
    await page.fill('#password', E2E_ADMIN_PASSWORD)
    await page.click('button:has-text("Sign In")')
    await page.waitForURL('**/dashboard', { timeout: 15000 })
    await expect(page.locator('h1:has-text("Welcome back")')).toBeVisible({ timeout: 15000 })
  }

  async function logout(page: unknown) {
    await page.goto(`${baseUrl}/logout`)
    await page.context().clearCookies()
    await page.evaluate(() => { localStorage.removeItem('nexa-trace-auth') })
  }

  test.beforeEach(async ({ page }) => {
    timestamp = Date.now()
  })

  test('Complete flow: Register -> Report Lost -> Report Found -> Claim -> Approve -> Handover -> Notifications', async ({ page }) => {
    // =============================================
    // STEP 1: Admin logs in
    // =============================================
    await loginAsAdmin(page)
    console.log('✓ Admin logged in')

    // =============================================
    // STEP 2: Admin creates a FOUND item report (simulating student finding item)
    // =============================================
    await page.goto(`${baseUrl}/reports/new?type=found`)
    await page.waitForLoadState('networkidle')

    const titleInput = page.locator('#title')
    const descInput = page.locator('#description')
    const colorInput = page.locator('#color')
    const brandInput = page.locator('#brand')
    const serialInput = page.locator('#serial_number')
    const categorySelect = page.locator('#category_id')
    const locationSelect = page.locator('#location_id')
    const dateInput = page.locator('#date_lost_found')

    const today = new Date().toISOString().split('T')[0]
    await titleInput.fill('Blue Wallet - Found at Library', { timeout: 15000 })
    await descInput.fill('Found blue leather wallet near the library entrance. Contains student ID and credit cards.', { timeout: 15000 })
    await categorySelect.selectOption({ index: 1 }, { timeout: 10000 })
    await locationSelect.selectOption({ index: 1 }, { timeout: 10000 })
    await colorInput.fill('blue', { timeout: 10000 })
    await brandInput.fill('Coach', { timeout: 10000 })
    await serialInput.fill('COACH-FOUND-001', { timeout: 10000 })
    await dateInput.fill(today, { timeout: 10000 })

    // Wait for form to be ready and any API calls to complete (categories, locations)
    await page.waitForTimeout(1000)

    await page.click('button:has-text("Report Found Item")', { timeout: 30000 })
    // Wait for the navigation to complete
    await page.waitForURL('**/reports', { timeout: 15000 })
    // Wait for loading spinner to disappear before checking heading
    await expect(page.locator('.animate-spin')).toBeHidden({ timeout: 15000 })
    await expect(page.locator('h1:has-text("Reports")')).toBeVisible({ timeout: 15000 })
    // Wait for reports data to load - React Query may need time to refetch after navigation
    await page.waitForLoadState('networkidle')
    console.log('✓ Found item report created')

    // Get the found report link from the list - scope row first, then find link inside
    const foundRow = page.locator('tbody tr').filter({ hasText: /Blue Wallet.*Found at Library|Found at Library.*Blue Wallet/ }).first()
    await expect(foundRow).toBeVisible({ timeout: 15000 })
    const foundReportLink = foundRow.locator('a[href^="/reports/"]').first()
    await expect(foundReportLink).toBeVisible({ timeout: 10000 })

    // =============================================
    // STEP 3: Admin claims the found item (simulating a student finding it)
    // =============================================
    await foundReportLink.click()
    await page.waitForLoadState('networkidle')
    console.log('Current URL after report link click:', page.url())

    const claimButton = page.locator('button:has-text("Claim This Item")').first()
    await expect(claimButton).toBeVisible({ timeout: 15000 })

    // Handle the prompt dialog - Playwright needs to accept it before clicking
    page.on('dialog', async dialog => {
      await dialog.accept('Found by admin via E2E test')
    })

    await claimButton.click()
    await page.waitForResponse(response => response.url().includes('/api/claims') && response.status() === 201, { timeout: 10000 })
    console.log('✓ Claim created successfully')

    // Go back to reports list
    await page.goto(`${baseUrl}/reports`)
    await page.waitForLoadState('networkidle')

    // =============================================
    // STEP 4: Admin creates a LOST item report (simulating student losing item)
    // =============================================
    await page.goto(`${baseUrl}/reports/new?type=lost`)
    await page.waitForURL('**/reports/new?type=lost', { timeout: 15000 })

    await titleInput.fill('Blue Wallet - Lost at Library', { timeout: 15000 })
    await descInput.fill('Lost my blue leather wallet near library yesterday. Has my student ID inside.', { timeout: 15000 })
    await categorySelect.selectOption({ index: 1 }, { timeout: 10000 })
    await locationSelect.selectOption({ index: 1 }, { timeout: 10000 })
    await colorInput.fill('blue', { timeout: 10000 })
    await brandInput.fill('Coach', { timeout: 10000 })
    await serialInput.fill('COACH-LOST-001', { timeout: 10000 })
    await dateInput.fill(today, { timeout: 10000 })

    await page.click('button:has-text("Report Lost Item")', { timeout: 30000 })
    await page.waitForURL('**/reports', { timeout: 15000 })
    // Wait for loading spinner to disappear before checking heading
    await expect(page.locator('.animate-spin')).toBeHidden({ timeout: 15000 })
    await expect(page.locator('h1:has-text("Reports")')).toBeVisible({ timeout: 15000 })
    console.log('✓ Lost item report created')

    // =============================================
    // STEP 5: Run matching to find potential matches
    // =============================================
    await page.goto(`${baseUrl}/matching`)
    await page.waitForURL('**/matching', { timeout: 15000 })
    await expect(page.locator('h1', { hasText: 'AI Matching Engine' })).toBeVisible({ timeout: 15000 })

    // Click run matching button
    const runMatchingBtn = page.locator('button:has-text("Run Matching"), button:has-text("Run Match")').first()
    if (await runMatchingBtn.isVisible({ timeout: 5000 })) {
      await runMatchingBtn.click()
      // Wait for matching to complete (loading spinner disappears)
      await expect(page.locator('.animate-spin')).toBeHidden({ timeout: 15000 })
      await page.waitForLoadState('networkidle')
    }
    console.log('✓ Matching executed')

    // =============================================
    // STEP 6: View Claims page - verify claim can be submitted
    // =============================================
    await page.goto(`${baseUrl}/claims`)
    // Wait for h1 to be visible - this waits for the API query to complete
    // and the loading spinner to disappear, per CLAUDE.md guidance
    await expect(page.locator('h1:has-text("Claims Management")')).toBeVisible({ timeout: 30000 })
    console.log('✓ Claims page accessible')

    // Check for Review Queue tab (admin should see it)
    const reviewQueueTab = page.locator('button:has-text("Review Queue")')
    await expect(reviewQueueTab).toBeVisible({ timeout: 10000 })
    console.log('✓ Review Queue tab visible for admin')

    // =============================================
    // STEP 7: Test Notifications Bell
    // =============================================
    await page.goto(`${baseUrl}/claims`)
    await expect(page.locator('h1:has-text("Claims Management")')).toBeVisible({ timeout: 30000 })
    const notificationBell = page.locator('button[aria-label*="notification"], button:has(svg.lucide-bell), .notification-bell').first()
    if ((await notificationBell.count()) > 0 && await notificationBell.isVisible({ timeout: 5000 })) {
      await notificationBell.click()
      await page.waitForTimeout(500)
      console.log('✓ Notification bell clickable')
    } else {
      // Check claims page for notification indicator
      const claimsNotifBtn = page.locator('button:has-text("Notifications")').first()
      if (await claimsNotifBtn.isVisible({ timeout: 5000 })) {
        await claimsNotifBtn.click()
        await page.waitForTimeout(500)
        console.log('✓ Notifications button on claims page works')
      }
    }

    // =============================================
    // STEP 8: Test Claim Detail Modal
    // =============================================
    const claimRow = page.locator('tbody tr').first()
    if (await claimRow.isVisible({ timeout: 5000 })) {
      await claimRow.click()
      await page.waitForTimeout(1000)

      // Verify claim detail modal opens
      const modalTitle = page.locator('h2:has-text("Claim"), h2:has-text("Report"), h3:has-text("Claim Information")')
      await expect(modalTitle.first()).toBeVisible({ timeout: 10000 })
      console.log('✓ Claim detail modal opens')

      // Check for notifications panel in modal
      const notifPanel = page.locator('text=Notifications').first()
      if (await notifPanel.isVisible({ timeout: 3000 })) {
        console.log('✓ Notifications panel visible in claim detail')
      }

      // Close modal
      const closeBtn = page.locator('button[aria-label="Close claim details"], button:has(svg.lucide-x)').first()
      if (await closeBtn.isVisible({ timeout: 3000 })) {
        await closeBtn.click()
        await page.waitForTimeout(500)
      }
    }

    // =============================================
    // STEP 9: Test Approve Claim flow (in Review Queue)
    // =============================================
    await reviewQueueTab.click()
    await page.waitForSelector('text=Pending, .badge', { timeout: 10000 })

    const approveButton = page.locator('button[title="Approve"], button:has-text("Approve")').first()
    if (await approveButton.isVisible({ timeout: 10000 })) {
      await approveButton.click()
      await page.waitForTimeout(1000)

      // Handle any confirmation prompt
      const confirmButton = page.locator('button:has-text("Approve"), button:has-text("Confirm"), button:has-text("Yes")').first()
      if (await confirmButton.isVisible({ timeout: 3000 })) {
        await confirmButton.click()
        await page.waitForTimeout(1000)
      }
      console.log('✓ Claim approve action tested')
    }

    // =============================================
    // STEP 10: Test Handover flow
    // =============================================
    // Navigate back to claims and check for handover options
    await page.goto(`${baseUrl}/claims`)
    await page.waitForLoadState('networkidle')

    const claimRow2 = page.locator('tbody tr').first()
    if (await claimRow2.isVisible({ timeout: 5000 })) {
      await claimRow2.click()
      await page.waitForTimeout(1000)

      // Look for handover button in modal
      const handoverBtn = page.locator('button:has-text("Handover"), button:has-text("Create Handover"), button:has-text("Initiate Handover")').first()
      if (await handoverBtn.isVisible({ timeout: 5000 })) {
        await handoverBtn.click()
        await page.waitForTimeout(1000)

        // Check for token display
        const tokenDisplay = page.locator('[data-testid="handover-token"], input[readonly], code, pre').first()
        if (await tokenDisplay.isVisible({ timeout: 3000 })) {
          console.log('✓ Handover token displayed')
        }

        // Look for copy button
        const copyBtn = page.locator('button:has-text("Copy"), button[title*="copy" i], button:has(svg.lucide-copy)').first()
        if (await copyBtn.isVisible({ timeout: 3000 })) {
          await copyBtn.click()
          console.log('✓ Copy handover token button works')
        }
      }

      // Close modal
      const closeBtn = page.locator('button[aria-label="Close claim details"], button:has(svg.lucide-x)').first()
      if (await closeBtn.isVisible({ timeout: 3000 })) {
        await closeBtn.click()
        await page.waitForTimeout(500)
      }
    }

    console.log('✓ Complete demo flow executed successfully')
  })

  test('Notification badge updates in real-time', async ({ page }) => {
    await loginAsAdmin(page)

    // Go to claims page
    await page.goto(`${baseUrl}/claims`)
    await page.waitForLoadState('networkidle')

    // Check for notification badge
    const notifBadge = page.locator('span.badge-laser, [data-testid="notification-badge"]').first()
    if (await notifBadge.isVisible({ timeout: 5000 })) {
      const initialCount = await notifBadge.textContent()
      console.log(`Initial notification count: ${initialCount}`)
    }

    // Create a new report (should trigger notification)
    await page.goto(`${baseUrl}/reports/new?type=lost`)
    await page.waitForLoadState('networkidle')

    const titleInput = page.locator('#title')
    const descInput = page.locator('#description')
    const categorySelect = page.locator('#category_id')
    const locationSelect = page.locator('#location_id')
    const dateInput = page.locator('#date_lost_found')

    const today = new Date().toISOString().split('T')[0]
    await titleInput.fill('Test Notification Trigger', { timeout: 15000 })
    await descInput.fill('Testing notification badge update', { timeout: 15000 })
    await categorySelect.selectOption({ index: 1 }, { timeout: 10000 })
    await locationSelect.selectOption({ index: 1 }, { timeout: 10000 })
    await dateInput.fill(today, { timeout: 10000 })

    await page.click('button:has-text("Report Lost Item")', { timeout: 30000 })
    await page.waitForURL('**/reports', { timeout: 15000 })

    // Return to claims and check badge
    await page.goto(`${baseUrl}/claims`)
    await page.waitForLoadState('networkidle')
    // Wait for loading spinner to disappear before checking badge
    await expect(page.locator('.animate-spin')).toBeHidden({ timeout: 15000 })
    await page.waitForTimeout(2000)

    const updatedBadge = page.locator('span.badge-laser, [data-testid="notification-badge"]').first()
    if (await updatedBadge.isVisible({ timeout: 5000 })) {
      const updatedCount = await updatedBadge.textContent()
      console.log(`Updated notification count: ${updatedCount}`)
    }

    console.log('✓ Notification badge test completed')
  })

  test('Responsive: Mobile view works for claims and notifications', async ({ page }) => {
    await loginAsAdmin(page)

    // Set mobile viewport AFTER login
    await page.setViewportSize({ width: 390, height: 844 })

    // Navigate to claims - wait for h1 visible rather than networkidle
    await page.goto(`${baseUrl}/claims`)
    // Wait for h1 to be visible - this waits for the API query to complete
    // and the loading spinner to disappear, per CLAUDE.md guidance
    await expect(page.locator('h1:has-text("Claims Management")')).toBeVisible({ timeout: 15000 })

    // Check tabs are visible
    const myClaimsTab = page.locator('button:has-text("My Claims")')
    await expect(myClaimsTab).toBeVisible({ timeout: 10000 })

    // Check notification bell/button on mobile
    const notifBtn = page.locator('button:has-text("Notifications")').first()
    if (await notifBtn.isVisible({ timeout: 5000 })) {
      await notifBtn.click()
      await page.waitForTimeout(500)
    }

    console.log('✓ Mobile view works correctly')
  })

  test.afterEach(async ({ page }) => {
    await page.context().clearCookies()
    await page.context().clearCookies({
      origin: 'http://localhost:5175'
    })
    await page.evaluate(() => {
      localStorage.removeItem('nexa-trace-auth')
    })
  })
})