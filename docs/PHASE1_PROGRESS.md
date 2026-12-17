# NEXA TRACE — Phase 1 Development Checkpoint

**Updated:** 2026-12-16  
**Branch:** `completed-project` (HEAD `24cd906` + working tree changes)

---

## Completed Fixes (USN + Gmail OTP Registration & Contract Alignment)

1. **Established consistent 3-step USN + OTP registration API contract:**
   - `POST /api/v1/auth/register/usn`: Requires `{ usn }` only (never requires or lets frontend invent `department`). Validates USN format (VTU `^[1-9][A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{3}$`, KTU, and Karnataka TUEK), checks `StudentRoster` (`full_name`, `department`, `is_active`), and returns verified `name` and `department`.
   - `POST /api/v1/auth/register/otp`: Requires `{ usn, email, password, display_name }` and derives `department` authoritatively from `StudentRoster` (rejects with `400` if an optional mismatched `department` is passed). Generates 6-digit OTP, stores Argon2id hash + pending registration `meta_data` in `otps`, sends email, and returns `otp_token` + `expires_in`.
   - `POST /api/v1/auth/register/otp/resend`: Implemented missing resend endpoint enforcing the 120s cooldown, invalidating the prior OTP, issuing a fresh OTP + `otp_token` while preserving pending registration `meta_data`.
   - `POST /api/v1/auth/register/verify`: Validates `{ otp_token, otp_code }` (checks purpose, `is_used`, expiry, max 5 attempts), creates active auto-approved `UserProfile` (`role=UserRole.STUDENT`, `registration_approved=True`, `is_active=True`) and `AuthUser`, calls `login_user(auth_user)`, sets session + `csrf_token`, and returns `201`.
2. **Resolved backend model & utility mismatches:**
   - `backend/app/models/otp.py`: Added `hash_otp`, `verify_otp`, `meta_data` (JSON), `is_used` (Boolean), `max_attempts=5`, UTC-aware `DateTime(timezone=True)` columns, and `_as_utc()` helper so SQLite/MySQL datetime comparisons do not raise `TypeError`.
   - `backend/app/models/institution.py`: Added `InstitutionSettings.get_settings()` classmethod used by `EmailService`.
   - `backend/app/utils/email.py`: Updated `EmailService.send_otp_email` signature to accept `to_email`, `otp_code`, `purpose`, `institution_name`, and `user_name` matching `auth.py`.
   - `backend/app/api/v1/auth.py`: Confirmed `timedelta` was already imported; fixed `roster_entry.full_name` (was `.name`), removed nonexistent `roster_entry.branch_code`, fixed `DEV MODE` debug check (`current_app.debug or current_app.testing`), and wired `login_user(auth_user)` on OTP verification.
3. **Resolved frontend bugs & API client contract (`frontend/src/services/api.ts`, `frontend/src/pages/Register.tsx`):**
   - Removed hardcoded `DEPARTMENTS` array and removed invented `department: DEPARTMENTS[0]` from `handleUSNSubmit`.
   - Displayed verified student `usn`, `name`, and `department` from backend on Step 2 (`password` step).
   - Fixed missing closing brace `}` on `handleOTPSubmit`.
   - Fixed bitwise OR `step === 'password' | step === 'otp'` → logical OR `step === 'password' || step === 'otp'`.
   - Fixed OTP **Verify and Continue** button so it is **not** disabled during `resendCooldown` (only `Resend OTP` is disabled during cooldown).
   - Updated `api.ts` and `Register.tsx` to store and pass `otp_token` + `otp_code` on verification and resend.
4. **Updated backend auth test suite (`backend/tests/test_auth.py`):**
   - Added tests for deprecated `/auth/register` (`410`), USN format/roster/department validation, full 3-step auto-activation + session/login, invalid OTP attempts + 5-attempt lockout (`429`), OTP expiry (`400`), and OTP resend cooldown + token rotation.
   - Updated admin-approval tests to seed pending users via DB helper `_create_pending_student` so existing admin-approval coverage remains active.
5. **Completed Claims Management Implementation (Claims.tsx + backend endpoints):**
   - **Frontend (`frontend/src/pages/Claims.tsx`):** Complete rewrite with role-based separation — "My Claims" tab for students, "Review Queue" tab for MODERATOR/ADMIN/SUPERADMIN. Features: search, filters, status badges, clickable rows opening full Claim Detail modal, inline approve/reject/under-review actions for reviewers. Claim Detail modal includes: claim status, status history/timestamps, linked report summary, privacy-filtered claimant info (name, email only), reporter info, ownership verification answers, reviewer notes, and review action buttons.
   - **Frontend (`frontend/src/services/api.ts`):** Added `getClaim(id: number)` method and updated `createClaim` to accept `ownership_verification_answer`.
   - **Frontend (`frontend/src/App.tsx`):** Removed non-existent `ClaimDetail` import and route (detail handled inline in Claims.tsx modal).
   - **Backend (`backend/app/api/v1/auth.py`):** Claims endpoints: `GET /api/v1/claims` (role-based filtering), `POST /api/v1/claims` (create with `ownership_verification_answer`), `GET /api/v1/claims/<id>` (single claim detail with status history), `PATCH /api/v1/claims/<id>` (approve/reject/under_review with `@role_required('MODERATOR','ADMIN','SUPERADMIN')`).
   - **Backend (`backend/app/models/report.py`):** Added `ownership_verification_answer: Mapped[str | None] = mapped_column(Text, nullable=True)` to Claim model.
   - **Database migration:** Manually applied `ownership_verification_answer` column to `claims` table via SQLite `ALTER TABLE`.
   - **E2E Tests (`frontend/e2e/verification.spec.ts`):** 24 tests covering:
     - Test 8: Student can submit claim as regular user
     - Test 11: Admin can approve claims via Review Queue
     - Test 11a: Moderator can view and review claims
     - Test 11b: Student cannot access review actions (UI-level security)
     - Test 19: Security - Student cannot access claim review actions
     - Test 20: Security - IDOR protection on claim detail access
     - Plus responsive design tests (15-17), security tests (18-20), and console error/image checks

---

## Files Modified in This Checkpoint

- `backend/app/models/otp.py`
- `backend/app/models/institution.py`
- `backend/app/utils/email.py`
- `backend/app/api/v1/auth.py`
- `backend/app/models/report.py` (added ownership_verification_answer)
- `backend/tests/test_auth.py`
- `frontend/src/services/api.ts`
- `frontend/src/pages/Register.tsx`
- `frontend/src/pages/Claims.tsx` (complete rewrite)
- `frontend/src/App.tsx` (removed ClaimDetail route)
- `frontend/e2e/verification.spec.ts` (24 tests: claim submission, admin/moderator review, security tests)
- `docs/PHASE1_PROGRESS.md` (updated)

---

## Tests Executed & Actual Results

1. **Python syntax & app import check:**
   - Command: `python -m py_compile app/api/v1/auth.py app/models/otp.py app/models/institution.py app/utils/email.py tests/test_auth.py` and `from app import create_app; create_app('testing')`
   - Result: **PASSED** (exit code `0`, `App OK, routes: 42`).
2. **Backend focused auth/registration/OTP/USN tests:**
   - Command: `pytest tests/test_auth.py -v`
   - Result: **36 passed in 8.72s** (0 failed).
3. **Full backend pytest suite:**
   - Command: `pytest -q`
   - Result: **115 passed, 1 skipped in 21.46s** (0 failed)
     - `tests/test_auth.py`: 36/36 passed
     - `tests/test_health.py`: 5/5 passed
     - `tests/test_matching_claims.py`: 16/16 passed (includes claim submission, approve, reject tests)
     - `tests/test_reports.py`: 35/35 passed
     - `tests/test_seed_data.py`: 14/14 passed
     - `tests/test_reset_passwords.py`: 8/8 passed (1 skipped)
4. **Frontend TypeScript check & production build:**
   - Command: `npx tsc --noEmit` and `npm run build` (`tsc && vite build`)
   - Result: **PASSED** (exit code `0`, `2006 modules transformed`, built in `6.26s`).

---

## Remaining Fixes / Open Items

1. **Alembic migration sync:** `StudentRoster` (`student_roster`), `OTP` (`otps`), and `InstitutionSettings` SMTP/departments columns need an Alembic migration generated/verified against MySQL when migrating the persistent database. The `ownership_verification_answer` column was manually added to `claims` table.
2. **ClaimStatus enum:** Already has all required statuses including DISPUTED (verified at line 54).
3. **Remaining core modules:** NLP semantic similarity integration, QR handover verification/UI, and final integration/security checks.

---

## Exact Next Task

1. Verify/generate Alembic migrations for `otps`, `student_roster`, `institution_settings`, and `claims` (ownership_verification_answer).
2. Proceed to NLP semantic matching and QR handover modules.
