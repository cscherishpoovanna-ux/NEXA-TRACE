# Known Limitations

- Automated browser tests (Playwright) are not fully green and are not part of the submission evidence. The workflow was verified by backend tests and manual walkthrough.
- The migration chain was verified on SQLite only. It has not been verified on a real MySQL installation.
- npm run lint still reports errors in the e2e and test files, and ruff check reports older warnings. These do not affect the running application.
- Email delivery needs a Gmail account with a Google App Password in the SMTP_* variables. Without it, the verification code is printed in the backend console (development only).
- The student roster check is off by default (REQUIRE_ROSTER_CHECK=false). Anyone who owns an email address can register with any unused USN. This is mitigated by email OTP verification, unique email and USN, rate limits, and the optional roster flag.
- Staff accounts behave exactly like student accounts in this version.
- Rate limits apply to registration and login attempts. The limiter keeps its counters in memory, so restarting the backend resets them.
- The application is a responsive website. There is no native mobile app.
