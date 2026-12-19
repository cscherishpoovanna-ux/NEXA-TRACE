# Design Decisions

## Authentication & Authorization

### Registration Flow Security (Dec 2024)

**Problem:** The `/register/complete` endpoint could be called without proper OTP verification, allowing account creation without authentication.

**Solution:** Restructured the registration flow to require OTP token upfront and validate it before allowing account creation.

**Changes:**
- Modified `register_complete()` in `backend/app/api/v1/auth.py` to require `otp_token` in request body
- Added validation chain: OTP token existence → purpose check → expired check → verified_at check → attempt count check
- OTP must be verified (have `verified_at` timestamp) before the complete endpoint will accept it
- Used OTP token once, then invalidated it

**Flow:**
1. Student enters USN → USN validation returns name/department
2. OTP sent to registered email
3. User enters OTP → OTP verified (sets `verified_at`)
4. User enters password → Call `/register/complete` with OTP token → Account created and activated

**Security tests added:** 5 new tests in `tests/test_auth.py` covering:
- `test_register_complete_requires_otp_token` - OTP token is required
- `test_register_complete_requires_verified_otp` - OTP must be verified
- `test_register_complete_replay_prevention` - OTP can only be used once
- `test_register_complete_expired_otp_fails` - Expired OTP rejected
- `test_register_complete_prevents_double_creation` - Cannot create duplicate accounts

### Multi-Step Registration

**Decision:** Consolidated 4 steps (USN validation → OTP sent → OTP verify → Password set) into 3 visible steps:
1. Student (USN entry + OTP sending combined)
2. OTP (Verification)
3. Password (Account creation)

**Rationale:** The "OTP sent" state is transient (happens synchronously during USN form submission), so it was removed from user-facing steps. The form still validates USN first to prevent OTP spam, but the user experience is cleaner with 3 steps.