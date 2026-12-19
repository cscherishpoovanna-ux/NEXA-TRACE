# Database Schema

## Authentication Models

### OTP Model (`app.models.otp.OTP`)

| Column | Type | Description |
|--------|------|-------------|
| `id` | Integer (PK) | Primary key |
| `token` | String(256) | Hashed OTP token |
| `hashed_token` | String(256) | SHA-256 hash of token for lookup |
| `email` | String(255) | Recipient email |
| `purpose` | Enum | `OTPPurpose.REGISTRATION`, `Login`, `ResetPassword`, etc. |
| `expires_at` | DateTime | UTC expiration timestamp |
| `verified_at` | DateTime | Nullable; set when OTP is verified |
| `is_used` | Boolean | Default False |
| `used_at` | DateTime | Nullable; set when OTP is consumed |
| `attempt_count` | Integer | Default 0 |
| `max_attempts` | Integer | Default 5 |
| `created_at` | DateTime | UTC creation timestamp |

**Important for Registration:** The `verified_at` column must be set in `/register/verify` before calling `/register/complete`. The complete endpoint checks `if not otp_record.verified_at` and rejects unverified OTPs.

### AuthUser Model (`app.models.auth.AuthUser`)

| Column | Type | Description |
|--------|------|-------------|
| `id` | Integer (PK) | Primary key, FK to `user_profile.id` |
| `password_hash` | String(255) | Argon2id hashed password |
| `password_changed_at` | DateTime | When password was last set |
| `mfa_status` | Enum | `DISABLED`, `ENABLED`, `ENFORCING` |
| `mfa_verified_at` | DateTime | Nullable |
| `csrf_token` | String(32) | For CSRF protection |
| `session_id` | String(256) | Current active session |

## User Profile Model

### UserProfile (`app.models.user.UserProfile`)

| Column | Type | Description |
|--------|------|-------------|
| `id` | Integer (PK) | Primary key |
| `email` | String(255) | Unique |
| `display_name` | String(255) | User's full name |
| `role` | Enum | `STUDENT`, `STAFF`, `ADMIN`, `SUPERADMIN` |
| `usn` | String(50) | Unique student ID (for students) |
| `department` | String(255) | Academic department |
| `is_active` | Boolean | Default True |
| `registration_approved` | Boolean | Default False for new registrations |
| `registration_approved_by` | Integer | FK to admin user |
| `registration_approved_at` | DateTime | When registration was approved |
| `created_at` | DateTime | UTC creation timestamp |
| `updated_at` | DateTime | UTC update timestamp |

## Registration Flow Tables

### Session Tracking
- Login sessions stored in `AuthUser.session_id` and `session` cookie
- Sessions are invalidated on logout or password change

### Audit Logging
`AuditLog` records all security-relevant events including:
- Registration attempts
- OTP verifications
- Account approvals
- Login attempts (success/failure)

---

## Database Migrations

Run `flask db migrate -m "message"` to generate migrations, then `flask db upgrade` to apply.