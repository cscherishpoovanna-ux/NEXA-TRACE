# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: demo_flow.spec.ts >> NEXA-TRACE Complete Demo Flow >> Complete flow: Register -> Report Lost -> Report Found -> Claim -> Approve -> Handover -> Notifications
- Location: e2e\demo_flow.spec.ts:35:3

# Error details

```
TimeoutError: page.waitForURL: Timeout 15000ms exceeded.
=========================== logs ===========================
waiting for navigation to "**/dashboard" until "load"
============================================================
```

# Page snapshot

```yaml
- generic [ref=e4]:
  - link "N NEXA TRACE" [ref=e6] [cursor=pointer]:
    - /url: ""
    - generic [ref=e7]: "N"
    - generic [ref=e9]: NEXA TRACE
  - generic [ref=e11]:
    - heading "Welcome Back" [level=1] [ref=e12]
    - paragraph [ref=e13]: Sign in to your account
    - generic [ref=e14]: Invalid email or password
    - generic [ref=e15]:
      - generic [ref=e16]:
        - generic [ref=e17]: Email Address
        - textbox "Email Address" [ref=e18]:
          - /placeholder: student@kit.edu.in
          - text: admin@nexatrace.test
      - generic [ref=e19]:
        - generic [ref=e20]: Password
        - generic [ref=e21]:
          - textbox "Password" [ref=e22]:
            - /placeholder: ••••••••
            - text: DemoPass123!
          - button [ref=e23] [cursor=pointer]
      - button "Sign In" [ref=e27] [cursor=pointer]
    - paragraph [ref=e29]:
      - text: Don't have an account?
      - link "Register" [ref=e30] [cursor=pointer]:
        - /url: /register
  - paragraph [ref=e31]: College Lost & Found Management System — Karavali Institute of Technology
```

# Test source

```ts
  1   | import { test, expect } from '@playwright/test'
  2   | 
  3   | const E2E_ADMIN_EMAIL = process.env.E2E_ADMIN_EMAIL || 'admin@nexatrace.test'
  4   | const E2E_ADMIN_PASSWORD = process.env.E2E_ADMIN_PASSWORD || 'DemoPass123!'
  5   | 
  6   | test.describe('NEXA-TRACE Complete Demo Flow', () => {
  7   |   const baseUrl = 'http://localhost:5175'
  8   | 
  9   |   let timestamp: number
  10  |   let studentAEmail: string
  11  |   let studentBEmail: string
  12  | 
  13  |   async function loginAsAdmin(page: any) {
  14  |     await page.goto(`${baseUrl}/login`)
  15  |     await page.fill('#email', E2E_ADMIN_EMAIL)
  16  |     await page.fill('#password', E2E_ADMIN_PASSWORD)
  17  |     await page.click('button:has-text("Sign In")')
  18  |     await page.waitForLoadState('networkidle')
> 19  |     await page.waitForURL('**/dashboard', { timeout: 15000 })
      |                ^ TimeoutError: page.waitForURL: Timeout 15000ms exceeded.
  20  |     await expect(page.locator('h1:has-text("Welcome back")')).toBeVisible({ timeout: 15000 })
  21  |   }
  22  | 
  23  |   async function logout(page: any) {
  24  |     await page.goto(`${baseUrl}/logout`)
  25  |     await page.context().clearCookies()
  26  |     await page.evaluate(() => { localStorage.removeItem('nexa-trace-auth') })
  27  |   }
  28  | 
  29  |   test.beforeEach(async ({ page }) => {
  30  |     timestamp = Date.now()
  31  |     studentAEmail = `student_a_${timestamp}@test.com`
  32  |     studentBEmail = `student_b_${timestamp}@test.com`
  33  |   })
  34  | 
  35  |   test('Complete flow: Register -> Report Lost -> Report Found -> Claim -> Approve -> Handover -> Notifications', async ({ page }) => {
  36  |     // =============================================
  37  |     // STEP 1: Admin logs in
  38  |     // =============================================
  39  |     await loginAsAdmin(page)
  40  |     console.log('✓ Admin logged in')
  41  | 
  42  |     // =============================================
  43  |     // STEP 2: Student A registers via USN flow (simulated - need email OTP)
  44  |     // In demo, we'll create a found report as admin
  45  |     // =============================================
  46  | 
  47  |     // =============================================
  48  |     // STEP 3: Admin creates a FOUND item report (simulating student finding item)
  49  |     // =============================================
  50  |     await page.goto(`${baseUrl}/reports/new?type=found`)
  51  |     await page.waitForLoadState('networkidle')
  52  | 
  53  |     const titleInput = page.locator('#title')
  54  |     const descInput = page.locator('#description')
  55  |     const colorInput = page.locator('#color')
  56  |     const brandInput = page.locator('#brand')
  57  |     const serialInput = page.locator('#serial_number')
  58  |     const categorySelect = page.locator('#category_id')
  59  |     const locationSelect = page.locator('#location_id')
  60  |     const dateInput = page.locator('#date_lost_found')
  61  | 
  62  |     const today = new Date().toISOString().split('T')[0]
  63  |     await titleInput.fill('Blue Wallet - Found at Library', { timeout: 15000 })
  64  |     await descInput.fill('Found blue leather wallet near the library entrance. Contains student ID and credit cards.', { timeout: 15000 })
  65  |     await categorySelect.selectOption({ index: 1 }, { timeout: 10000 })
  66  |     await locationSelect.selectOption({ index: 1 }, { timeout: 10000 })
  67  |     await colorInput.fill('blue', { timeout: 10000 })
  68  |     await brandInput.fill('Coach', { timeout: 10000 })
  69  |     await serialInput.fill('COACH-FOUND-001', { timeout: 10000 })
  70  |     await dateInput.fill(today, { timeout: 10000 })
  71  | 
  72  |     // Wait for form to be ready and any API calls to complete (categories, locations)
  73  |     await page.waitForTimeout(1000)
  74  | 
  75  |     await page.click('button:has-text("Report Found Item")', { timeout: 30000 })
  76  |     // Wait for the navigation to complete
  77  |     await page.waitForURL('**/reports', { timeout: 15000 })
  78  |     // Wait for loading spinner to disappear before checking heading
  79  |     await expect(page.locator('.animate-spin')).toBeHidden({ timeout: 15000 })
  80  |     await expect(page.locator('h1:has-text("Reports")')).toBeVisible({ timeout: 15000 })
  81  |     console.log('✓ Found item report created')
  82  | 
  83  |     // =============================================
  84  |     // STEP 4: Admin creates a LOST item report (simulating student losing item)
  85  |     // =============================================
  86  |     await page.goto(`${baseUrl}/reports/new?type=lost`)
  87  |     await page.waitForURL('**/reports/new?type=lost', { timeout: 15000 })
  88  | 
  89  |     await titleInput.fill('Blue Wallet - Lost at Library', { timeout: 15000 })
  90  |     await descInput.fill('Lost my blue leather wallet near library yesterday. Has my student ID inside.', { timeout: 15000 })
  91  |     await categorySelect.selectOption({ index: 1 }, { timeout: 10000 })
  92  |     await locationSelect.selectOption({ index: 1 }, { timeout: 10000 })
  93  |     await colorInput.fill('blue', { timeout: 10000 })
  94  |     await brandInput.fill('Coach', { timeout: 10000 })
  95  |     await serialInput.fill('COACH-LOST-001', { timeout: 10000 })
  96  |     await dateInput.fill(today, { timeout: 10000 })
  97  | 
  98  |     await page.click('button:has-text("Report Lost Item")', { timeout: 30000 })
  99  |     await page.waitForURL('**/reports', { timeout: 15000 })
  100 |     // Wait for loading spinner to disappear before checking heading
  101 |     await expect(page.locator('.animate-spin')).toBeHidden({ timeout: 15000 })
  102 |     await expect(page.locator('h1:has-text("Reports")')).toBeVisible({ timeout: 15000 })
  103 |     console.log('✓ Lost item report created')
  104 | 
  105 |     // =============================================
  106 |     // STEP 5: Run matching to find potential matches
  107 |     // =============================================
  108 |     await page.goto(`${baseUrl}/matching`)
  109 |     await page.waitForURL('**/matching', { timeout: 15000 })
  110 |     await expect(page.locator('h1', { hasText: 'AI Matching Engine' })).toBeVisible({ timeout: 15000 })
  111 | 
  112 |     // Click run matching button
  113 |     const runMatchingBtn = page.locator('button:has-text("Run Matching"), button:has-text("Run Match")').first()
  114 |     if (await runMatchingBtn.isVisible({ timeout: 5000 })) {
  115 |       await runMatchingBtn.click()
  116 |       // Wait for matching to complete (loading spinner disappears)
  117 |       await expect(page.locator('.animate-spin')).toBeHidden({ timeout: 15000 })
  118 |       await page.waitForLoadState('networkidle')
  119 |     }
```