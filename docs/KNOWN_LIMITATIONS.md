# Known Limitations

## Features Not Yet Implemented

- **Theme toggle** — The application uses a dark theme only. No light theme option is available.
- **Direct registration** — The `ALLOW_DIRECT_REGISTRATION` environment variable exists but is set to `false`. The OTP endpoints exist but are not connected to the UI registration flow (registration requires admin approval).
- **Single Dashboard component** — The Dashboard component uses role-based inline conditionals rather than separate components per role. This is a simplified pattern that works but is not architecturally ideal.

## Test Environment

- Automated browser tests (Playwright E2E) were run in a local development environment. The `frontend/e2e/auth.spec.ts` file tests authentication flows and role-based navigation.
- The migration chain was verified on SQLite only. It has not been verified on a real MySQL installation.
- `npm run lint` reports errors in test files. `ruff check` reports pre-existing warnings related to SQLAlchemy 2.0 deprecation notices. These do not affect the running application.
- Email delivery needs a Gmail account with a Google App Password in the SMTP_* variables. Without it, the verification code is printed in the backend console (development only).

## Configuration and Security

- The student roster check is off by default (`REQUIRE_ROSTER_CHECK=false`). Anyone who owns an email address can register with any unused USN. This is mitigated by email OTP verification, unique email and USN, rate limits, and the optional roster flag.
- Staff accounts behave exactly like student accounts in this version.
- Rate limits apply to registration and login attempts. The limiter keeps its counters in memory, so restarting the backend resets them.

## Backend Tests Skipped

- 1 backend test is skipped in the test suite (pytest reports `1 skipped`).

## Application Architecture

- The application is a responsive website. There is no native mobile app.
- Session persistence uses browser localStorage; clearing it logs the user out.