# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: verification.spec.ts >> NEXA-TRACE Frontend Acceptance Tests >> 1. Login - Admin user can login successfully
- Location: e2e\verification.spec.ts:56:3

# Error details

```
Error: expect(page).toHaveURL(expected) failed

Expected pattern: /\/dashboard/
Received string:  "http://localhost:5175/login"
Timeout: 20000ms

Call log:
  - Expect "toHaveURL" with timeout 20000ms
    43 × locator resolved to <html lang="en">…</html>
       - unexpected value "http://localhost:5175/login"

```

```yaml
- link "N NEXA TRACE":
  - /url: /login
- heading "Welcome Back" [level=1]
- paragraph: Sign in to your account
- text: Invalid email or password Email Address
- textbox "Email Address":
  - /placeholder: student@kit.edu.in
  - text: admin@nexatrace.test
- text: Password
- textbox "Password":
  - /placeholder: ••••••••
  - text: DemoPass123!
- button:
  - img
- button "Sign In"
- paragraph:
  - text: Don't have an account?
  - link "Register":
    - /url: /register
- paragraph: College Lost & Found Management System — Karavali Institute of Technology
```

# Test source

```ts
  1   | import { test, expect } from '@playwright/test'
  2   | 
  3   | const E2E_ADMIN_EMAIL = process.env.E2E_ADMIN_EMAIL || 'admin@nexatrace.test'
  4   | const E2E_ADMIN_PASSWORD = process.env.E2E_ADMIN_PASSWORD || 'DemoPass123!'
  5   | 
  6   | test.describe('NEXA-TRACE Frontend Acceptance Tests', () => {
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
  18  |     // Wait for navigation to dashboard (client-side via React Router)
  19  |     await page.waitForLoadState('networkidle')
  20  |     await page.waitForFunction(() => window.location.pathname === '/dashboard' || document.body.textContent?.includes('Total Reports'), 15000)
  21  |     await expect(page.locator('h1:has-text("Welcome back")')).toBeVisible({ timeout: 15000 })
  22  |   }
  23  | 
  24  |   async function fillReportBasics(page: any) {
  25  |     // Use locators which auto-retry on failure
  26  |     const titleInput = page.locator('#title')
  27  |     const descInput = page.locator('#description')
  28  |     const colorInput = page.locator('#color')
  29  |     const brandInput = page.locator('#brand')
  30  |     const serialInput = page.locator('#serial_number')
  31  |     const categorySelect = page.locator('#category_id')
  32  |     const locationSelect = page.locator('#location_id')
  33  | 
  34  |     // Wait for form to be stable (categories/locations loaded)
  35  |     await page.waitForLoadState('networkidle')
  36  | 
  37  |     // Use fill that retries via locator
  38  |     await titleInput.fill('Blue Wallet', { timeout: 15000 })
  39  |     await descInput.fill('Leather wallet with credit cards', { timeout: 15000 })
  40  | 
  41  |     // Select options with proper wait
  42  |     await categorySelect.selectOption({ index: 1 }, { timeout: 10000 })
  43  |     await locationSelect.selectOption({ index: 1 }, { timeout: 10000 })
  44  | 
  45  |     await colorInput.fill('blue', { timeout: 10000 })
  46  |     await brandInput.fill('Coach', { timeout: 10000 })
  47  |     await serialInput.fill('COACH12345', { timeout: 10000 })
  48  |   }
  49  | 
  50  |   test.beforeEach(async ({ page }) => {
  51  |     timestamp = Date.now()
  52  |     studentAEmail = `student_a_${timestamp}@test.com`
  53  |     studentBEmail = `student_b_${timestamp}@test.com`
  54  |   })
  55  | 
  56  |   test('1. Login - Admin user can login successfully', async ({ page }) => {
  57  |     await page.goto(baseUrl)
  58  |     await page.click('text=Sign In')
  59  | 
  60  |     await expect(page.locator('#email')).toBeVisible()
  61  |     await page.fill('#email', E2E_ADMIN_EMAIL)
  62  |     await page.fill('#password', E2E_ADMIN_PASSWORD)
  63  |     await page.click('button:has-text("Sign In")')
  64  | 
  65  |     await expect(page.locator('text=Welcome Back')).toBeVisible({ timeout: 15000 })
> 66  |     await expect(page).toHaveURL(/\/dashboard/)
      |                        ^ Error: expect(page).toHaveURL(expected) failed
  67  |   })
  68  | 
  69  |   test.fixme('2. Student Registration - New user can register via USN flow', async ({ page }) => {
  70  |     await page.goto(`${baseUrl}/register`)
  71  | 
  72  |     // Step 1: USN verification
  73  |     await page.fill('#usn', '4KM23AI008')
  74  |     await page.click('button:has-text("Continue")')
  75  | 
  76  |     await page.waitForSelector('#displayName', { timeout: 10000 })
  77  | 
  78  |     // Step 2: Create account with password
  79  |     await page.fill('#displayName', 'Student A Test')
  80  |     await page.fill('#email', studentAEmail)
  81  |     await page.fill('#password', 'TestPass123!@#')
  82  |     await page.fill('#confirmPassword', 'TestPass123!@#')
  83  |     await page.click('button:has-text("Send Verification Code")')
  84  | 
  85  |     await page.waitForSelector('#otp', { timeout: 10000 })
  86  | 
  87  |     // Step 3: OTP verification - for testing, we'll check the flow progresses
  88  |     // Note: In production this would require actual Gmail delivery
  89  |     await page.click('button:has-text("Verify and Continue")')
  90  | 
  91  |     await expect(page.locator('h1:has-text("Welcome")')).toBeVisible({ timeout: 15000 })
  92  |   })
  93  | 
  94  |   test('3. Student Dashboard - Logged in student sees dashboard', async ({ page }) => {
  95  |     await loginAsAdmin(page)
  96  |     await page.goto(`${baseUrl}/dashboard`)
  97  |     await expect(page.locator('h1:has-text("Welcome back")')).toBeVisible()
  98  |     await expect(page.locator('text=Total Reports')).toBeVisible()
  99  |   })
  100 | 
  101 |   test('4. Lost Item Reporting - Student can create a lost report', async ({ page }) => {
  102 |     await loginAsAdmin(page)
  103 | 
  104 |     await page.goto(`${baseUrl}/reports/new?type=LOST`)
  105 |     await page.waitForLoadState('networkidle')
  106 | 
  107 |     const titleInput = page.locator('#title')
  108 |     const descInput = page.locator('#description')
  109 |     const colorInput = page.locator('#color')
  110 |     const brandInput = page.locator('#brand')
  111 |     const serialInput = page.locator('#serial_number')
  112 |     const categorySelect = page.locator('#category_id')
  113 |     const locationSelect = page.locator('#location_id')
  114 | 
  115 |     await titleInput.fill('Blue Wallet LOST', { timeout: 15000 })
  116 |     await descInput.fill('Leather wallet with credit cards', { timeout: 15000 })
  117 |     await categorySelect.selectOption({ index: 1 }, { timeout: 10000 })
  118 |     await locationSelect.selectOption({ index: 1 }, { timeout: 10000 })
  119 |     await colorInput.fill('blue', { timeout: 10000 })
  120 |     await brandInput.fill('Coach', { timeout: 10000 })
  121 |     await serialInput.fill('COACH12345LOST', { timeout: 10000 })
  122 | 
  123 |     await page.click('button:has-text("Report Lost Item")')
  124 |     await page.waitForFunction(() => window.location.pathname === '/reports', null, 30000)
  125 |     await expect(page.locator('h1:has-text("Reports")')).toBeVisible()
  126 |   })
  127 | 
  128 |   test('5. Found Item Reporting - Student can create a found report', async ({ page }) => {
  129 |     await loginAsAdmin(page)
  130 | 
  131 |     await page.goto(`${baseUrl}/reports/new?type=FOUND`)
  132 |     await page.waitForLoadState('networkidle')
  133 | 
  134 |     const titleInput = page.locator('#title')
  135 |     const descInput = page.locator('#description')
  136 |     const colorInput = page.locator('#color')
  137 |     const brandInput = page.locator('#brand')
  138 |     const serialInput = page.locator('#serial_number')
  139 |     const categorySelect = page.locator('#category_id')
  140 |     const locationSelect = page.locator('#location_id')
  141 | 
  142 |     await titleInput.fill('Found Wallet FOUND', { timeout: 15000 })
  143 |     await descInput.fill('Leather wallet found at library', { timeout: 15000 })
  144 |     await categorySelect.selectOption({ index: 1 }, { timeout: 10000 })
  145 |     await locationSelect.selectOption({ index: 1 }, { timeout: 10000 })
  146 |     await colorInput.fill('blue', { timeout: 10000 })
  147 |     await brandInput.fill('Coach', { timeout: 10000 })
  148 |     await serialInput.fill('COACH67890FOUND', { timeout: 10000 })
  149 | 
  150 |     await page.click('button:has-text("Report Found Item")')
  151 |     await page.waitForFunction(() => window.location.pathname === '/reports', null, 30000)
  152 |     await expect(page.locator('h1:has-text("Reports")')).toBeVisible()
  153 |   })
  154 | 
  155 |   test('6. Image Upload - Image can be uploaded with report', async ({ page }) => {
  156 |     await loginAsAdmin(page)
  157 | 
  158 |     await page.goto(`${baseUrl}/reports/new?type=LOST`)
  159 |     await page.waitForLoadState('networkidle')
  160 | 
  161 |     const titleInput = page.locator('#title')
  162 |     const descInput = page.locator('#description')
  163 |     const categorySelect = page.locator('#category_id')
  164 |     const locationSelect = page.locator('#location_id')
  165 |     const fileInput = page.locator('input[type="file"]')
  166 | 
```