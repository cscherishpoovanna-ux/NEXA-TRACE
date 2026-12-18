# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: verification.spec.ts >> NEXA-TRACE Frontend Acceptance Tests >> 8. Claim Submission - Student can submit claim as regular user
- Location: e2e\verification.spec.ts:197:3

# Error details

```
Test timeout of 90000ms exceeded.
```

```
Error: page.waitForFunction: Test timeout of 90000ms exceeded.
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
> 20  |     await page.waitForFunction(() => window.location.pathname === '/dashboard' || document.body.textContent?.includes('Total Reports'), 15000)
      |                ^ Error: page.waitForFunction: Test timeout of 90000ms exceeded.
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
  66  |     await expect(page).toHaveURL(/\/dashboard/)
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
```