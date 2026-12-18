import { defineConfig, devices } from '@playwright/test'

// E2E credentials - must match those used by e2e_setup.py
const E2E_ADMIN_EMAIL = process.env.E2E_ADMIN_EMAIL || 'admin@nexatrace.test'
const E2E_ADMIN_PASSWORD = process.env.E2E_ADMIN_PASSWORD || 'DemoPass123!'

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: 1,
  reporter: 'html',
  timeout: 90000,
  expect: {
    timeout: 20000,
  },
  use: {
    baseURL: 'http://localhost:5175',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
    // Pass credentials to tests via environment variables
    ...(process.env.E2E_ADMIN_EMAIL ? {} : { E2E_ADMIN_EMAIL: E2E_ADMIN_EMAIL }),
    ...(process.env.E2E_ADMIN_PASSWORD ? {} : { E2E_ADMIN_PASSWORD: E2E_ADMIN_PASSWORD }),
  },

  webServer: {
    // Uses existing servers on localhost:5000 (Flask) and localhost:5175 (Vite)
    // Run `python start_e2e_backend.py` and `npm run dev` manually first
    url: 'http://localhost:5175',
    reuseExistingServer: true,
    timeout: 30000,
    env: {
      E2E_ADMIN_EMAIL: E2E_ADMIN_EMAIL,
      E2E_ADMIN_PASSWORD: E2E_ADMIN_PASSWORD,
      E2E_STUDENT_A_PASSWORD: process.env.E2E_STUDENT_A_PASSWORD || 'StudentA123!',
      E2E_STUDENT_B_PASSWORD: process.env.E2E_STUDENT_B_PASSWORD || 'StudentB123!',
      RATE_LIMIT_ENABLED: 'false',
      MFA_ENABLED: 'false',
    },
  },

  projects: [
    {
      name: 'e2e-tests',
      use: {
        ...devices['Desktop Chrome'],
        E2E_ADMIN_EMAIL: E2E_ADMIN_EMAIL,
        E2E_ADMIN_PASSWORD: E2E_ADMIN_PASSWORD,
      },
    },
  ],
})