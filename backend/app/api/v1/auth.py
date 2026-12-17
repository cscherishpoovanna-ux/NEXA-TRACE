"""
backend/app/api/v1/auth.py
Authentication routes: register, login, logout, me (profile), password reset.
Uses Flask-WTF CSRF, Flask-Login sessions, Flask-Limiter rate limiting.
"""

import logging
import re
import secrets
from datetime import UTC, datetime, timezone, timedelta
from functools import wraps

from flask import Blueprint, jsonify, request, session, current_app
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_login import LoginManager, current_user, login_user, logout_user

from app import db
from app.models.audit import AuditLog
from app.models.auth import AuthUser, MFAStatus
from app.models.institution import InstitutionSettings
from app.models.location import Location
from app.models.matching import MatchingConfigVersion, ReportMatch
from app.models.otp import OTP, OTPPurpose, _as_utc
from app.models.handover import Handover, HandoverStatus
from app.models.notification import Notification, NotificationType
from app.models.report import Claim, ClaimStatus, Report, ReportStatus, ReportType, ReportStatusHistory
from app.models.student_roster import StudentRoster
from app.models.user import UserProfile, UserRole
from app.utils.email import email_service
from app.utils.notifications import notify

logger = logging.getLogger(__name__)

# Create blueprint for auth routes
auth_bp = Blueprint("auth", __name__)

# Login manager instance (will be attached to app in factory)
login_manager = LoginManager()


# Global limiter instance - will be initialized in init_auth
# Using module-level Limiter (not attached to app yet) for decorator support
limiter = Limiter(key_func=get_remote_address)


def init_auth(app):
    """Initialize auth extensions with the given Flask app."""
    rate_limit_enabled = app.config.get("RATE_LIMIT_ENABLED", True)
    if rate_limit_enabled:
        app.config["RATELIMIT_ENABLED"] = True
        limiter.init_app(app)
    login_manager.init_app(app)
    login_manager.user_loader(load_user)
    login_manager.login_view = "auth.login"


@login_manager.user_loader
def load_user(user_id: str):
    """Load user by ID for Flask-Login."""
    try:
        return AuthUser.query.get(int(user_id))
    except (ValueError, TypeError):
        return None


def role_required(*roles):
    """Decorator to require specific roles for an endpoint.

    Rejects MFA-pending sessions (password-only authentication) to prevent
    role escalation through incomplete MFA verification.
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user or not current_user.is_authenticated:
                return jsonify({"message": "Authentication required"}), 401

            # Reject MFA-pending sessions for role decorators
            if current_user.is_mfa_enabled() and not session.get("mfa_verified"):
                return jsonify({
                    "message": "MFA verification required",
                    "mfa_required": True
                }), 401

            if current_user.profile.role not in roles:
                required = ", ".join(r.value for r in UserRole if r.value in roles)
                return jsonify({
                    "message": f"Insufficient permissions. Required role: {required}"
                }), 403

            return f(*args, **kwargs)
        return decorated_function
    return decorator


def superadmin_required(f):
    """Decorator to require SUPERADMIN role."""
    return role_required(UserRole.SUPERADMIN)(f)


def admin_required(f):
    """Decorator to require ADMIN or SUPERADMIN role."""
    return role_required(UserRole.ADMIN, UserRole.SUPERADMIN)(f)


def moderator_required(f):
    """Decorator to require MODERATOR, ADMIN, or SUPERADMIN role."""
    return role_required(UserRole.MODERATOR, UserRole.ADMIN, UserRole.SUPERADMIN)(f)


def login_required_custom(f):
    """Decorator to require authentication - compatible with Flask-Login.

    For MFA-enabled users, this also requires MFA verification to be completed.
    Does NOT allow pending MFA sessions (password-only authentication).
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Must be fully authenticated via Flask-Login
        if not current_user or not current_user.is_authenticated:
            # Check if this is a pending MFA session
            pending_user_id = session.get("pending_mfa_user_id")
            if pending_user_id:
                # Load the user to check if MFA is enabled
                from app.models.auth import AuthUser
                auth_user = AuthUser.query.get(pending_user_id)
                if auth_user and auth_user.is_mfa_enabled():
                    return jsonify({
                        "message": "MFA verification required",
                        "mfa_required": True
                    }), 401
            return jsonify({"message": "Authentication required"}), 401
        # For MFA-enabled users, require mfa_verified to be True
        if current_user.is_mfa_enabled() and not session.get("mfa_verified"):
            return jsonify({
                "message": "MFA verification required",
                "mfa_required": True
            }), 401
        return f(*args, **kwargs)
    return decorated_function


def login_required_mfa_optional(f):
    """Decorator to require authentication, but allows MFA-pending users.

    Useful for MFA setup and status endpoints where MFA verification
    should not be required (or is part of the flow).
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user or not current_user.is_authenticated:
            return jsonify({"message": "Authentication required"}), 401
        # Allow MFA-pending users to access
        return f(*args, **kwargs)
    return decorated_function


def csrf_protected(f):
    """Decorator to require CSRF token validation for unsafe methods.

    Returns 401 for unauthenticated requests before CSRF check.
    Only validates CSRF token if user is authenticated.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            # CSRF protection for POST, PUT, PATCH, DELETE

            # Check authentication first - return 401 before CSRF if not authenticated
            if not current_user or not current_user.is_authenticated:
                return jsonify({"message": "Authentication required"}), 401

            token_header = request.headers.get("X-CSRF-Token")
            form_token = request.form.get("csrf_token")
            json_token = request.json.get("csrf_token") if request.is_json and request.json else None

            # Accept token from header, form, or JSON body
            submitted_token = token_header or form_token or json_token

            if not submitted_token:
                return jsonify({"message": "Invalid or missing CSRF token"}), 403

            if submitted_token != current_user.csrf_token:
                logger.warning(f"CSRF token mismatch from {request.remote_addr}")
                return jsonify({"message": "CSRF token validation failed"}), 403

        return f(*args, **kwargs)
    return decorated_function


# === Validation helpers ===

def validate_email(email: str) -> bool:
    """Validate email format."""
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return re.match(pattern, email) is not None


def validate_password(password: str) -> tuple[bool, str]:
    """Validate password meets security requirements."""
    if len(password) < 8:
        return False, "Password must be at least 8 characters"
    if len(password) > 128:
        return False, "Password must be less than 128 characters"
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter"
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter"
    if not re.search(r"\d", password):
        return False, "Password must contain at least one digit"
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False, "Password must contain at least one special character"
    return True, ""


def validate_usn(usn: str) -> bool:
    """Validate USN format (University Seat Number).

    Supports multiple Indian university formats:
    - VTU format: 1 digit + 2 letters + 2 digits + 2 letters + 3 digits (e.g., 4KM23AI008)
    - KTU format: 2 digits + 2 letters + 3 digits + 2-3 letters (e.g., 21AL123ABC)
    - Karnataka TUEK format: 2 letters + 2 digits + letter + 2 digits + letter + 3 digits
      (e.g., AL12A12B123)
    """
    vtu_pattern = r"^[1-9][A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{3}$"
    # KTU format: YYLLDDDCCC (2 digits, 2 letters, 3 digits, 2-3 letters)
    ktu_pattern = r"^[0-9]{2}[A-Z]{2}[0-9]{3}[A-Z]{2,3}$"
    # Karnataka format: LLDLLDLLD (2 letters, 2 digits, 1 letter, 2 digits, 1 letter, 3 digits)
    karnataka_pattern = r"^[A-Z]{2}[0-9]{2}[A-Z][0-9]{2}[A-Z][0-9]{3}$"

    return (
        re.match(vtu_pattern, usn) is not None
        or re.match(ktu_pattern, usn) is not None
        or re.match(karnataka_pattern, usn) is not None
    )


# === API Routes ===

# === New Registration Flow: USN Validation + Gmail OTP + Auto-Activation ===

@auth_bp.post("/auth/register/usn")
@limiter.limit("20/hour")
def register_validate_usn():
    """
    Step 1: Validate USN against official student roster.
    Checks: USN format, roster existence, active status, no duplicate registration.
    Returns verified student name, department, and institution info.
    """
    data = request.get_json() or {}
    usn = data.get("usn", "").strip().upper()
    department = data.get("department", "").strip()
    email = data.get("email", "").lower().strip()

    if not usn:
        return jsonify({"message": "USN is required"}), 400

    if not validate_usn(usn):
        return jsonify({
            "message": "Invalid USN format. Expected VTU (e.g., 4KM23AI008), KTU (e.g., 21AL123ABC), or TUEK (e.g., AL12A12B123)"
        }), 400

    # Check if USN already registered
    existing_profile = UserProfile.query.filter_by(usn=usn).first()
    if existing_profile:
        return jsonify({"message": "This USN is already registered"}), 409

    # Validate against official student roster
    roster_entry = StudentRoster.query.filter_by(usn=usn).first()
    if not roster_entry:
        return jsonify({"message": "USN not found in official student roster"}), 404

    if not roster_entry.is_active:
        return jsonify({"message": "This USN is no longer active"}), 403

    # Validate department only if explicitly passed; never require it from client
    if department and roster_entry.department != department:
        return jsonify({
            "message": f"Department mismatch. This USN belongs to {roster_entry.department} department"
        }), 400

    # Check if email already registered
    if email:
        existing_email = UserProfile.query.filter_by(email=email).first()
        if existing_email:
            return jsonify({"message": "Email already registered"}), 409

    institution = InstitutionSettings.get_settings()

    return jsonify({
        "message": "USN validated successfully",
        "usn": roster_entry.usn,
        "name": roster_entry.full_name,
        "department": roster_entry.department,
        "joining_year": roster_entry.joining_year,
        "institution_name": institution.name if institution else "NEXA TRACE",
    }), 200


@auth_bp.post("/auth/register/otp")
@limiter.limit("5/hour")
def register_send_otp():
    """
    Step 2: Generate and send Gmail OTP after successful USN validation.
    Requires: usn, email, password, display_name.
    Derives department authoritatively from StudentRoster.
    """
    data = request.get_json() or {}
    usn = data.get("usn", "").strip().upper()
    requested_department = data.get("department", "").strip()
    email = data.get("email", "").lower().strip()
    password = data.get("password", "")
    display_name = data.get("display_name", "").strip()

    if not all([usn, email, password, display_name]):
        return jsonify({"message": "All fields are required: usn, email, password, display_name"}), 400

    if not validate_usn(usn):
        return jsonify({"message": "Invalid USN format"}), 400

    if not validate_email(email):
        return jsonify({"message": "Valid email is required"}), 400

    valid_pwd, pwd_msg = validate_password(password)
    if not valid_pwd:
        return jsonify({"message": pwd_msg}), 400

    if len(display_name) > 120:
        return jsonify({"message": "Display name must be 120 characters or less"}), 400

    if UserProfile.query.filter_by(usn=usn).first():
        return jsonify({"message": "This USN is already registered"}), 409

    if UserProfile.query.filter_by(email=email).first():
        return jsonify({"message": "Email already registered"}), 409

    roster_entry = StudentRoster.query.filter_by(usn=usn, is_active=True).first()
    if not roster_entry:
        return jsonify({"message": "USN not found in official student roster"}), 404

    if requested_department and roster_entry.department != requested_department:
        return jsonify({
            "message": f"Department mismatch. This USN belongs to {roster_entry.department} department"
        }), 400

    department = roster_entry.department
    now = datetime.now(UTC)

    existing_otp = (
        OTP.query.filter_by(email=email, purpose=OTPPurpose.REGISTRATION, is_used=False)
        .order_by(OTP.created_at.desc())
        .first()
    )
    if existing_otp and not existing_otp.is_expired():
        created_at = _as_utc(existing_otp.created_at)
        if not existing_otp.can_resend() or (created_at and (now - created_at).total_seconds() < 120):
            return jsonify({
                "message": "OTP already sent. Please wait before requesting a new one.",
                "resend_cooldown": 120,
            }), 429

    otp_code = str(secrets.randbelow(900000) + 100000)
    otp_hash = OTP.hash_otp(otp_code)

    temp_auth = AuthUser()
    temp_auth.set_password(password)

    otp_record = OTP(
        email=email,
        otp_hash=otp_hash,
        purpose=OTPPurpose.REGISTRATION,
        expires_at=now + timedelta(minutes=5),
        resend_cooldown_until=now + timedelta(seconds=120),
        meta_data={
            "usn": usn,
            "department": department,
            "display_name": display_name,
            "password_hash": temp_auth.password_hash,
        },
    )

    db.session.add(otp_record)
    db.session.commit()

    institution = InstitutionSettings.get_settings()
    email_sent = email_service.send_otp_email(
        to_email=email,
        otp_code=otp_code,
        purpose="registration",
        institution_name=institution.name if institution else "NEXA TRACE",
        user_name=display_name,
    )

    if not email_sent:
        if current_app.debug or current_app.testing:
            logger.info(f"DEV MODE - OTP for {email}: {otp_code}")
        else:
            logger.error(f"Failed to send OTP email to {email}")
            return jsonify({"message": "Failed to send OTP. Please try again."}), 500

    logger.info(f"OTP sent for registration: {email} (USN: {usn})")

    return jsonify({
        "message": "OTP sent to your email",
        "email": email,
        "otp_token": otp_record.id,
        "expires_in": 300,
    }), 200


@auth_bp.post("/auth/register/otp/resend")
@limiter.limit("5/hour")
def register_resend_otp():
    """
    Resend registration OTP using existing otp_token or usn.
    Enforces a 120-second cooldown and preserves pending registration payload.
    """
    data = request.get_json() or {}
    otp_token = data.get("otp_token")
    usn = data.get("usn", "").strip().upper()

    existing_otp = None
    if otp_token:
        existing_otp = db.session.get(OTP, otp_token)
    elif usn:
        candidates = (
            OTP.query.filter_by(purpose=OTPPurpose.REGISTRATION, is_used=False)
            .order_by(OTP.created_at.desc())
            .all()
        )
        for candidate in candidates:
            if (candidate.meta_data or {}).get("usn") == usn:
                existing_otp = candidate
                break

    if not existing_otp or existing_otp.purpose != OTPPurpose.REGISTRATION:
        return jsonify({"message": "No pending registration found. Please restart registration."}), 404

    now = datetime.now(UTC)
    created_at = _as_utc(existing_otp.created_at)
    if not existing_otp.can_resend() or (created_at and (now - created_at).total_seconds() < 120):
        return jsonify({
            "message": "Please wait before requesting a new OTP.",
            "resend_cooldown": 120,
        }), 429

    meta = dict(existing_otp.meta_data or {})
    if not all([meta.get("usn"), meta.get("department"), meta.get("display_name"), meta.get("password_hash")]):
        return jsonify({"message": "Registration data incomplete. Please start over."}), 400

    existing_otp.is_used = True
    otp_code = str(secrets.randbelow(900000) + 100000)
    new_otp = OTP(
        email=existing_otp.email,
        otp_hash=OTP.hash_otp(otp_code),
        purpose=OTPPurpose.REGISTRATION,
        expires_at=now + timedelta(minutes=5),
        resend_cooldown_until=now + timedelta(seconds=120),
        meta_data=meta,
    )
    db.session.add(new_otp)
    db.session.commit()

    institution = InstitutionSettings.get_settings()
    email_sent = email_service.send_otp_email(
        to_email=new_otp.email,
        otp_code=otp_code,
        purpose="registration",
        institution_name=institution.name if institution else "NEXA TRACE",
        user_name=meta.get("display_name"),
    )
    if not email_sent and not (current_app.debug or current_app.testing):
        return jsonify({"message": "Failed to send OTP. Please try again."}), 500

    return jsonify({
        "message": "A new OTP has been sent to your email",
        "email": new_otp.email,
        "otp_token": new_otp.id,
        "expires_in": 300,
    }), 200


@auth_bp.post("/auth/register/verify")
@limiter.limit("10/hour")
def register_verify_otp():
    """
    Step 3: Verify OTP and create user account with automatic activation.
    No admin approval required - account is active immediately on successful verification.
    """
    data = request.get_json() or {}
    otp_token = data.get("otp_token")
    otp_code = (data.get("otp_code") or data.get("otp") or "").strip()
    usn_fallback = data.get("usn", "").strip().upper()

    if not otp_code or (not otp_token and not usn_fallback):
        return jsonify({"message": "OTP token and code are required"}), 400

    if len(otp_code) != 6 or not otp_code.isdigit():
        return jsonify({"message": "Invalid OTP format"}), 400

    otp_record = db.session.get(OTP, otp_token) if otp_token else None
    if otp_record is None and usn_fallback:
        candidates = (
            OTP.query.filter_by(purpose=OTPPurpose.REGISTRATION, is_used=False)
            .order_by(OTP.created_at.desc())
            .all()
        )
        for candidate in candidates:
            if (candidate.meta_data or {}).get("usn") == usn_fallback:
                otp_record = candidate
                break

    if not otp_record:
        return jsonify({"message": "Invalid or expired OTP"}), 400

    if otp_record.purpose != OTPPurpose.REGISTRATION:
        return jsonify({"message": "Invalid OTP type"}), 400

    if otp_record.is_used:
        return jsonify({"message": "OTP already used"}), 400

    if otp_record.is_expired():
        return jsonify({"message": "OTP has expired"}), 400

    if otp_record.attempt_count >= otp_record.max_attempts:
        otp_record.is_used = True
        db.session.commit()
        return jsonify({"message": "Too many failed attempts. Please request a new OTP."}), 429

    if not OTP.verify_otp(otp_record.otp_hash, otp_code):
        otp_record.attempt_count += 1
        otp_record.last_attempt_at = datetime.now(UTC)
        db.session.commit()
        remaining = max(0, otp_record.max_attempts - otp_record.attempt_count)
        return jsonify({"message": "Invalid OTP", "attempts_remaining": remaining}), 401

    now = datetime.now(UTC)
    otp_record.is_used = True
    otp_record.used_at = now
    db.session.commit()

    meta = otp_record.meta_data or {}
    usn = meta.get("usn")
    department = meta.get("department")
    display_name = meta.get("display_name")
    password_hash = meta.get("password_hash")
    email = otp_record.email

    if not all([usn, department, display_name, password_hash]):
        logger.error(f"Missing registration data in OTP metadata: {meta}")
        return jsonify({"message": "Registration data incomplete. Please start over."}), 400

    if UserProfile.query.filter_by(usn=usn).first():
        return jsonify({"message": "This USN was registered while verifying. Please contact support."}), 409

    if UserProfile.query.filter_by(email=email).first():
        return jsonify({"message": "This email was registered while verifying. Please contact support."}), 409

    try:
        profile = UserProfile(
            email=email,
            display_name=display_name,
            role=UserRole.STUDENT,
            usn=usn,
            department=department,
            registration_approved=True,
            registration_approved_at=now,
            is_active=True,
        )
        db.session.add(profile)
        db.session.flush()

        auth_user = AuthUser(
            profile_id=profile.id,
            mfa_status=MFAStatus.DISABLED,
        )
        auth_user.password_hash = password_hash
        auth_user.password_changed_at = now
        db.session.add(auth_user)
        db.session.flush()

        session_id = auth_user.generate_session()
        login_user(auth_user)
        session.permanent = True
        session["user_id"] = auth_user.id
        session["session_id"] = session_id

        db.session.commit()

        logger.info(f"User registered and activated: {email} (USN: {usn})")

        return jsonify({
            "message": "Registration successful! Your account is now active.",
            "user": {
                "id": profile.id,
                "email": profile.email,
                "display_name": profile.display_name,
                "role": profile.role.value if isinstance(profile.role, UserRole) else profile.role,
                "usn": profile.usn,
                "department": profile.department,
                "is_active": profile.is_active,
                "created_at": profile.created_at.isoformat(),
                "updated_at": profile.updated_at.isoformat(),
            },
            "csrf_token": auth_user.csrf_token,
            "expires_in": 300,
        }), 201

    except Exception as e:
        db.session.rollback()
        logger.error(f"Account creation failed after OTP verification for {email}: {e}")
        return jsonify({"message": "Account creation failed. Please try again."}), 500


# === Legacy registration endpoint (deprecated - kept for backward compatibility) ===
@auth_bp.post("/auth/register")
@limiter.limit("10/hour")
def register():
    """
    Legacy registration endpoint - DEPRECATED.
    Redirects to new USN+OTP flow or returns info about new flow.
    """
    return jsonify({
        "message": "This endpoint is deprecated. Please use the new registration flow: /auth/register/usn -> /auth/register/otp -> /auth/register/verify",
        "flow": [
            "POST /auth/register/usn - Validate USN against roster",
            "POST /auth/register/otp - Send OTP to email",
            "POST /auth/register/verify - Verify OTP and activate account"
        ]
    }), 410


@auth_bp.post("/auth/login")
@limiter.limit("10/minute")
def login_route():
    """
    Login endpoint.
    Validates credentials and creates session with CSRF token.
    Rate limited to 10 per minute.
    """
    data = request.get_json() or {}
    email = data.get("email", "").lower().strip()
    password = data.get("password", "")

    # Basic validation
    if not email or not password:
        return jsonify({"message": "Email and password are required"}), 400

    # Find user
    profile = UserProfile.query.filter_by(email=email).first()
    if not profile:
        logger.debug(f"Login attempt for unregistered email: {email}")
        return jsonify({"message": "Invalid email or password"}), 401

    auth_user = AuthUser.query.filter_by(profile_id=profile.id).first()
    if not auth_user:
        logger.debug(f"No auth user found for profile: {profile.id}")
        return jsonify({"message": "Invalid email or password"}), 401

    logger.debug(f"Checking password for user {email}, role={profile.role}, approved={profile.registration_approved}")
    # Verify password
    if not auth_user.check_password(password):
        auth_user.record_failed_login()
        db.session.commit()
        return jsonify({"message": "Invalid email or password"}), 401

    # Reject unapproved, rejected, or inactive accounts
    if not profile.registration_approved:
        return jsonify({"message": "Invalid email or password"}), 401
    if profile.registration_rejection_reason:
        return jsonify({"message": "Invalid email or password"}), 401
    if not profile.is_active:
        return jsonify({"message": "Invalid email or password"}), 401

    # Check if account is locked (handle both timezone-aware and naive datetimes)
    locked_until = auth_user.account_locked_until
    if locked_until:
        if locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        if datetime.now(UTC) < locked_until:
            remaining = int((locked_until - datetime.now(UTC)).total_seconds() // 60)
            return jsonify({
                "message": f"Account temporarily locked. Try again in {remaining} minutes."
            }), 403

    # Record successful login
    auth_user.record_successful_login(request.remote_addr)

    # Check if MFA is globally enabled AND user has MFA enabled
    if current_app.config.get("MFA_ENABLED", False) and auth_user.is_mfa_enabled():
        # Logout any existing session first to ensure clean state
        logout_user()

        # Generate new session (invalidates any previous sessions)
        session_id = auth_user.generate_session()

        # Do NOT call login_user() yet - store pending_mfa_user_id instead
        # User must verify TOTP before being fully logged in
        # Clear all session data to prevent partial authentication from persisting
        session.clear()
        session.permanent = True
        session["pending_mfa_user_id"] = auth_user.id
        session["session_id"] = session_id
        session["mfa_verified"] = False

        db.session.commit()

        logger.info(f"User logged in with MFA: {email} from {request.remote_addr}")

        return jsonify({
            "message": "MFA verification required",
            "user": {
                "id": profile.id,
                "email": profile.email,
                "display_name": profile.display_name,
                "role": profile.role.value if isinstance(profile.role, UserRole) else profile.role,
                "usn": profile.usn,
                "department": profile.department,
                "is_active": profile.is_active,
            },
            "mfa_required": True,
            "csrf_token": auth_user.csrf_token,
        }), 200

    # Generate new session (invalidates any previous sessions)
    session_id = auth_user.generate_session()

    # Login via Flask-Login
    login_user(auth_user)
    session.permanent = True
    session["user_id"] = auth_user.id
    session["session_id"] = session_id

    db.session.commit()

    logger.info(f"User logged in: {email} from {request.remote_addr}")

    return jsonify({
        "message": "Login successful",
        "user": {
            "id": profile.id,
            "email": profile.email,
            "display_name": profile.display_name,
            "role": profile.role.value if isinstance(profile.role, UserRole) else profile.role,
            "usn": profile.usn,
            "department": profile.department,
            "is_active": profile.is_active,
            "created_at": profile.created_at.isoformat(),
            "updated_at": profile.updated_at.isoformat(),
        },
        "csrf_token": auth_user.csrf_token,
    }), 200


@auth_bp.post("/auth/logout")
def logout():
    """
    Logout endpoint.
    Clears session cookie and invalidates CSRF token.
    """
    if current_user and current_user.is_authenticated:
        current_user.invalidate_session()
        db.session.commit()
        logger.info(f"User logged out: {current_user.profile.email}")

    logout_user()
    session.clear()

    return jsonify({"message": "Logout successful"}), 200


@auth_bp.get("/auth/me")
@login_required_custom
def me():
    """
    Get current user profile.
    Requires authentication via session cookie.
    MFA verification required for MFA-enabled users.
    """
    profile = current_user.profile

    return jsonify({
        "id": profile.id,
        "email": profile.email,
        "display_name": profile.display_name,
        "role": profile.role.value if isinstance(profile.role, UserRole) else profile.role,
        "usn": profile.usn,
        "department": profile.department,
        "avatar_url": profile.avatar_url,
        "is_active": profile.is_active,
        "is_mfa_enabled": current_user.is_mfa_enabled(),
        "last_login_at": current_user.last_login_at.isoformat() if current_user.last_login_at else None,
        "password_last_changed": current_user.password_changed_at.isoformat(),
        "created_at": profile.created_at.isoformat(),
        "updated_at": profile.updated_at.isoformat(),
    }), 200


@auth_bp.patch("/auth/profile")
@login_required_custom
@csrf_protected
def update_profile():
    """
    Update user profile (display name, phone).
    Requires authentication and valid CSRF token.
    """
    data = request.get_json() or {}
    profile = current_user.profile

    display_name = data.get("display_name")
    phone = data.get("phone")

    if display_name is not None:
        if len(display_name) > 120:
            return jsonify({"message": "Display name must be 120 characters or less"}), 400
        profile.display_name = display_name.strip()

    if phone is not None:
        if len(phone) > 20:
            return jsonify({"message": "Phone number must be 20 characters or less"}), 400
        # Validate phone format (optional but recommended)
        if phone and not re.match(r"^[0-9+\-\s()]+$", phone):
            return jsonify({"message": "Invalid phone number format"}), 400
        profile.phone = phone.strip() if phone else None

    db.session.commit()

    return jsonify({
        "message": "Profile updated",
        "user": {
            "id": profile.id,
            "display_name": profile.display_name,
            "phone": profile.phone,
        }
    }), 200


@auth_bp.patch("/auth/password")
@login_required_custom
@csrf_protected
def update_password():
    """
    Update user password.
    Requires current password verification and valid CSRF token.
    """
    data = request.get_json() or {}
    current_pwd = data.get("current_password", "")
    new_password = data.get("new_password", "")

    if not current_pwd or not new_password:
        return jsonify({"message": "Current and new password are required"}), 400

    # Verify current password
    if not current_user.check_password(current_pwd):
        return jsonify({"message": "Current password is incorrect"}), 401

    # Validate new password
    valid_pwd, pwd_msg = validate_password(new_password)
    if not valid_pwd:
        return jsonify({"message": pwd_msg}), 400

    # Update password
    current_user.set_password(new_password)
    current_user.password_changed_at = datetime.now(UTC)
    db.session.commit()

    logger.info(f"Password changed for user {current_user.profile.email}")

    return jsonify({"message": "Password updated successfully"}), 200


@auth_bp.get("/auth/csrf-token")
@login_required_custom
def get_csrf_token():
    """
    Get a fresh CSRF token for the current session.
    Useful when the token expires between requests.
    """
    if not current_user or not current_user.is_authenticated:
        return jsonify({"message": "Authentication required"}), 401

    # Generate a new CSRF token
    current_user.csrf_token = secrets.token_urlsafe(32)
    db.session.commit()

    return jsonify({"csrf_token": current_user.csrf_token}), 200


@auth_bp.post("/auth/change-role")
@superadmin_required
@csrf_protected
def change_role():
    """
    Superadmin-only endpoint to change a user's role.
    Requires valid CSRF token.
    """
    data = request.get_json() or {}
    user_id = data.get("user_id")
    new_role = data.get("role")

    if not user_id or not new_role:
        return jsonify({"message": "User ID and new role are required"}), 400

    if new_role not in [r.value for r in UserRole]:
        return jsonify({"message": "Invalid role specified"}), 400

    auth_user = AuthUser.query.get(user_id)
    if not auth_user:
        return jsonify({"message": "User not found"}), 404

    auth_user.profile.role = new_role
    db.session.commit()

    logger.info(f"Role changed for user {auth_user.profile.email} to {new_role}")

    return jsonify({
        "message": f"Role updated to {new_role}",
        "user": {
            "id": auth_user.profile.id,
            "email": auth_user.profile.email,
            "role": auth_user.profile.role.value if isinstance(auth_user.profile.role, UserRole) else auth_user.profile.role,
        }
    }), 200


# === MFA/TOTP Endpoints ===

@auth_bp.post("/auth/mfa/setup")
@login_required_mfa_optional
@csrf_protected
def setup_mfa():
    """
    Setup TOTP-based MFA for the current user.
    Returns a provisioning URI for QR code generation.
    """
    if current_user.is_mfa_enabled():
        return jsonify({"message": "MFA already enabled"}), 400

    # Generate a new TOTP secret
    import pyotp
    current_user.mfa_secret = pyotp.random_base32()
    db.session.commit()

    # Generate provisioning URI for QR code
    provisioning_uri = pyotp.totp.TOTP(current_user.mfa_secret).provisioning_uri(
        name=current_user.profile.email,
        issuer_name="NEXA-TRACE LNF"
    )

    logger.info(f"MFA setup initiated for user {current_user.profile.email}")

    return jsonify({
        "provisioning_uri": provisioning_uri,
        "secret": current_user.mfa_secret,  # For manual entry if QR not supported
    }), 200


@auth_bp.post("/auth/mfa/verify")
@login_required_custom
@csrf_protected
def verify_mfa():
    """
    Verify TOTP code and enable MFA.
    Requires the 6-digit code from authenticator app.
    """
    data = request.get_json() or {}
    totp_code = data.get("totp_code", "")

    if not totp_code:
        return jsonify({"message": "TOTP code is required"}), 400

    if not current_user.mfa_secret:
        return jsonify({"message": "MFA not setup. Call /auth/mfa/setup first"}), 400

    import pyotp
    totp = pyotp.TOTP(current_user.mfa_secret)

    if not totp.verify(totp_code, valid_window=1):
        logger.warning(f"Invalid MFA code for user {current_user.profile.email}")
        return jsonify({"message": "Invalid TOTP code"}), 401

    # Enable MFA with enforced status
    current_user.mfa_status = MFAStatus.ENFORCED
    db.session.commit()

    logger.info(f"MFA enabled for user {current_user.profile.email}")

    return jsonify({
        "message": "MFA enabled successfully",
        "is_mfa_enabled": True,
    }), 200


@auth_bp.post("/auth/mfa/disable")
@login_required_custom
@csrf_protected
def disable_mfa():
    """
    Disable MFA for the current user.
    Requires current password verification.
    """
    data = request.get_json() or {}
    password = data.get("password", "")

    if not password:
        return jsonify({"message": "Current password is required"}), 400

    if not current_user.check_password(password):
        return jsonify({"message": "Invalid password"}), 401

    # Disable MFA
    current_user.mfa_status = MFAStatus.DISABLED
    current_user.mfa_secret = None
    db.session.commit()

    logger.info(f"MFA disabled for user {current_user.profile.email}")

    return jsonify({
        "message": "MFA disabled successfully",
        "is_mfa_enabled": False,
    }), 200


@auth_bp.get("/auth/mfa/status")
@login_required_custom
def mfa_status():
    """
    Get the current MFA status for the authenticated user.
    """
    return jsonify({
        "mfa_status": current_user.mfa_status.value,
        "is_mfa_enabled": current_user.is_mfa_enabled(),
    }), 200


@auth_bp.post("/auth/mfa/verify-login")
def verify_mfa_login():
    """
    Verify MFA code during login.
    Returns full login response on success, or session data for MFA-requiring users.
    This endpoint is separate from verify_mfa() as it's called during login flow.
    """
    data = request.get_json() or {}
    totp_code = data.get("totp_code", "")

    # Require CSRF token for this endpoint too
    token_header = request.headers.get("X-CSRF-Token")
    form_token = request.form.get("csrf_token")
    json_token = request.json.get("csrf_token") if request.json else None
    submitted_token = token_header or form_token or json_token

    if not submitted_token:
        return jsonify({"message": "CSRF token required"}), 403

    # Get user from pending MFA session (not yet fully logged in)
    pending_user_id = session.get("pending_mfa_user_id")
    if not pending_user_id:
        return jsonify({"message": "MFA verification required"}), 401

    auth_user = AuthUser.query.get(pending_user_id)
    if not auth_user:
        session.clear()
        return jsonify({"message": "Invalid MFA session"}), 401

    if submitted_token != auth_user.csrf_token:
        return jsonify({"message": "CSRF token validation failed"}), 403

    if not totp_code:
        return jsonify({"message": "TOTP code is required"}), 400

    if not auth_user.mfa_secret:
        return jsonify({"message": "MFA not set up"}), 400

    import pyotp
    totp = pyotp.TOTP(auth_user.mfa_secret)

    if not totp.verify(totp_code, valid_window=1):
        logger.warning(f"Invalid MFA login code for user {auth_user.profile.email}")
        return jsonify({"message": "Invalid TOTP code"}), 401

    # MFA verified - complete login by calling login_user() NOW
    login_user(auth_user)
    session.permanent = True
    session["user_id"] = auth_user.id
    session["mfa_verified"] = True
    # Clear the pending_mfa_user_id - it's no longer needed
    session.pop("pending_mfa_user_id", None)

    logger.info(f"MFA verified for user {auth_user.profile.email}")

    return jsonify({
        "message": "MFA verified successfully",
        "user": {
            "id": auth_user.profile.id,
            "email": auth_user.profile.email,
            "display_name": auth_user.profile.display_name,
            "role": auth_user.profile.role.value if isinstance(auth_user.profile.role, UserRole) else auth_user.profile.role,
            "usn": auth_user.profile.usn,
            "department": auth_user.profile.department,
            "is_active": auth_user.profile.is_active,
        },
        "mfa_required": False,
    }), 200


# === Notifications Endpoints ===

@auth_bp.get("/notifications/unread-count")
@login_required_custom
def get_notifications_unread_count():
    """
    Get count of unread notifications for the authenticated user.
    """
    from app.models.notification import Notification

    count = Notification.query.filter_by(
        user_id=current_user.profile.id,
        is_read=False
    ).count()

    return jsonify({"unread_count": count}), 200


@auth_bp.get("/notifications")
@login_required_custom
def list_notifications():
    """
    List notifications for the authenticated user.
    Supports pagination and filtering by read status.
    Query params: page, per_page, is_read, type
    """
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    is_read = request.args.get("is_read")
    notification_type = request.args.get("type")

    query = Notification.query.filter_by(user_id=current_user.profile.id)

    if is_read is not None:
        if is_read.lower() in ("true", "1", "yes"):
            query = query.filter_by(is_read=True)
        elif is_read.lower() in ("false", "0", "no"):
            query = query.filter_by(is_read=False)

    if notification_type:
        try:
            query = query.filter_by(type=NotificationType(notification_type))
        except ValueError:
            return jsonify({"message": "Invalid notification type"}), 400

    query = query.order_by(Notification.created_at.desc())

    total = query.count()
    notifications = query.offset((page - 1) * per_page).limit(per_page).all()

    notifications_data = []
    for n in notifications:
        notifications_data.append({
            "id": n.id,
            "type": n.type.value,
            "title": n.title,
            "message": n.message,
            "claim_id": n.claim_id,
            "report_id": n.report_id,
            "is_read": n.is_read,
            "read_at": n.read_at.isoformat() if n.read_at else None,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        })

    return jsonify({
        "notifications": notifications_data,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": (total + per_page - 1) // per_page,
    }), 200


# === Admin Registration Approval Endpoints ===

@auth_bp.get("/admin/registrations/pending")
@admin_required
@csrf_protected
def list_pending_registrations():
    """
    List all pending registration approvals.
    ADMIN and SUPERADMIN roles authorized.
    """
    pending_profiles = UserProfile.query.filter_by(
        registration_approved=False,
        is_demo=False  # Exclude demo users
    ).order_by(UserProfile.created_at.desc()).all()

    registrations = []
    for profile in pending_profiles:
        registrations.append({
            "id": profile.id,
            "email": profile.email,
            "display_name": profile.display_name,
            "role": profile.role.value if isinstance(profile.role, UserRole) else profile.role,
            "usn": profile.usn,
            "department": profile.department,
            "created_at": profile.created_at.isoformat() if profile.created_at else None,
        })

    return jsonify({
        "message": f"Found {len(registrations)} pending registrations",
        "registrations": registrations,
    }), 200


@auth_bp.post("/admin/registrations/<int:user_id>/approve")
@admin_required
@csrf_protected
def approve_registration(user_id):
    """
    Approve a pending registration.
    ADMIN and SUPERADMIN roles authorized.
    Creates an audit log entry for the approval.
    """
    profile = UserProfile.query.get(user_id)
    if not profile:
        return jsonify({"message": "User not found"}), 404

    if profile.registration_approved:
        return jsonify({"message": "Registration already approved"}), 400

    if profile.is_demo:
        return jsonify({"message": "Cannot approve demo user"}), 400

    # Approve the registration
    profile.registration_approved = True
    profile.registration_approved_by_id = current_user.id
    profile.registration_approved_at = datetime.now(UTC)

    # Create audit log
    audit_log = AuditLog(
        actor_id=current_user.id,
        actor_email=current_user.profile.email,
        action="registration_approve",
        resource_type="user_profile",
        resource_id=profile.id,
        detail=f"Approved registration for {profile.email}",
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string[:500] if request.user_agent else None,
    )
    db.session.add(audit_log)

    db.session.commit()

    # Notify user their registration was approved
    notify(
        user_id=profile.id,
        notification_type=NotificationType.REGISTRATION_COMPLETED,
        title="Registration Approved",
        message="Your registration has been approved. You can now log in to NEXA TRACE.",
    )

    logger.info(f"Registration approved: {profile.email} by {current_user.profile.email}")

    return jsonify({
        "message": "Registration approved successfully",
        "user": {
            "id": profile.id,
            "email": profile.email,
            "display_name": profile.display_name,
            "role": profile.role.value if isinstance(profile.role, UserRole) else profile.role,
            "registration_approved": profile.registration_approved,
            "registration_approved_at": profile.registration_approved_at.isoformat(),
        },
    }), 200


@auth_bp.post("/admin/registrations/<int:user_id>/reject")
@admin_required
@csrf_protected
def reject_registration(user_id):
    """
    Reject a pending registration with a reason.
    ADMIN and SUPERADMIN roles authorized.
    Creates an audit log entry for the rejection.
    """
    profile = UserProfile.query.get(user_id)
    if not profile:
        return jsonify({"message": "User not found"}), 404

    if profile.registration_approved:
        return jsonify({"message": "Registration already approved"}), 400

    if profile.is_demo:
        return jsonify({"message": "Cannot reject demo user"}), 400

    data = request.get_json() or {}
    reason = data.get("reason", "").strip()

    if not reason:
        return jsonify({"message": "Rejection reason is required"}), 400

    if len(reason) > 500:
        return jsonify({"message": "Rejection reason must be 500 characters or less"}), 400

    # Reject the registration
    profile.registration_approved = False
    profile.registration_rejection_reason = reason
    profile.registration_approved_by_id = current_user.id
    profile.registration_approved_at = datetime.now(UTC)

    # Create audit log
    audit_log = AuditLog(
        actor_id=current_user.id,
        actor_email=current_user.profile.email,
        action="registration_reject",
        resource_type="user_profile",
        resource_id=profile.id,
        detail=f"Rejected registration for {profile.email}: {reason}",
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string[:500] if request.user_agent else None,
    )
    db.session.add(audit_log)

    db.session.commit()

    # Notify user their registration was rejected
    notify(
        user_id=profile.id,
        notification_type=NotificationType.REGISTRATION_COMPLETED,
        title="Registration Rejected",
        message=f"Your registration was rejected: {reason}",
    )

    logger.info(f"Registration rejected: {profile.email} by {current_user.profile.email} - {reason}")

    return jsonify({
        "message": "Registration rejected successfully",
        "user": {
            "id": profile.id,
            "email": profile.email,
            "display_name": profile.display_name,
            "role": profile.role.value if isinstance(profile.role, UserRole) else profile.role,
            "registration_approved": profile.registration_approved,
            "registration_rejection_reason": profile.registration_rejection_reason,
        },
    }), 200


# === Matching Endpoints ===

@auth_bp.get("/matching")
@role_required(UserRole.ADMIN, UserRole.STAFF, UserRole.MODERATOR, UserRole.SUPERADMIN)
def list_matching_configs():
    """
    List matching configuration versions.
    Returns the active configuration if one exists.
    ADMIN, STAFF, MODERATOR authorized.
    """
    active_config = MatchingConfigVersion.query.filter_by(is_active=True).first()
    if active_config:
        return jsonify({
            "active_config": {
                "id": active_config.id,
                "version_name": active_config.version_name,
                "is_active": active_config.is_active,
                "is_demo": active_config.is_demo,
                "weights": {
                    "name": active_config.weight_name,
                    "description": active_config.weight_description,
                    "category": active_config.weight_category,
                    "location": active_config.weight_location,
                    "color": active_config.weight_color,
                    "brand": active_config.weight_brand,
                },
                "thresholds": {
                    "auto_approve": active_config.threshold_auto_approve,
                    "review": active_config.threshold_review,
                    "hidden_below": active_config.threshold_hidden,
                },
                "created_at": active_config.created_at.isoformat() if active_config.created_at else None,
                "created_by_id": active_config.created_by_id,
            }
        }), 200
    return jsonify({"active_config": None}), 200


def _get_match_band(score: float, thresholds: dict) -> str:
    """Determine match band based on score and thresholds."""
    if score >= thresholds["auto_approve"]:
        return "VERY_STRONG"
    elif score >= thresholds["review"]:
        return "GOOD"
    elif score >= thresholds["hidden_below"]:
        return "POSSIBLE"
    return "LOW"


def _get_matching_conflicting_attributes(scores: dict, weights: dict) -> tuple[list[str], list[str]]:
    """Determine matching and conflicting attributes based on individual scores."""
    matching = []
    conflicting = []
    # Consider a score >= 80 as matching, < 50 as conflicting
    for attr, score in scores.items():
        if score >= 80:
            matching.append(attr)
        elif score < 50:
            conflicting.append(attr)
    return matching, conflicting


def _run_matching_for_report(found_report_id):
    """Helper to run matching for a FOUND report against LOST reports."""
    import pyotp
    import re
    from difflib import SequenceMatcher

    found_report = Report.query.get(found_report_id)
    if not found_report or found_report.report_type != ReportType.FOUND:
        return {"message": "Found report not found or not a FOUND item"}, 404

    active_config = MatchingConfigVersion.query.filter_by(is_active=True).first()
    if not active_config:
        active_config = MatchingConfigVersion.query.order_by(MatchingConfigVersion.created_at.desc()).first()

    if not active_config:
        return {"message": "No matching configuration available"}, 400

    weights = {
        "name": active_config.weight_name,
        "description": active_config.weight_description,
        "category": active_config.weight_category,
        "location": active_config.weight_location,
        "color": active_config.weight_color,
        "brand": active_config.weight_brand,
    }

    thresholds = {
        "auto_approve": active_config.threshold_auto_approve,
        "review": active_config.threshold_review,
        "hidden_below": active_config.threshold_hidden,
    }

    lost_reports = Report.query.filter(
        Report.report_type == ReportType.LOST,
        Report.status.in_([ReportStatus.ACTIVE, ReportStatus.REPORTED]),
    ).all()

    matches = []
    for lost in lost_reports:
        total_score = 0.0
        scores = {}

        # Name similarity
        if found_report.item_name and lost.item_name:
            name_sim = SequenceMatcher(None, found_report.item_name.lower(), lost.item_name.lower()).ratio()
            scores["name"] = name_sim * 100
        else:
            scores["name"] = 0

        # Description similarity
        if found_report.description and lost.description:
            desc_sim = SequenceMatcher(None, found_report.description.lower(), lost.description.lower()).ratio()
            scores["description"] = desc_sim * 100
        else:
            scores["description"] = 0

        # Category match
        scores["category"] = 100.0 if found_report.category_id == lost.category_id and found_report.category_id else 0

        # Location proximity (same location = 100)
        scores["location"] = 100.0 if found_report.location_id == lost.location_id and found_report.location_id else 0

        # Color match
        scores["color"] = 100.0 if found_report.color and lost.color and found_report.color.lower() == lost.color.lower() else 0

        # Brand match
        scores["brand"] = 100.0 if found_report.brand and lost.brand and found_report.brand.lower() == lost.brand.lower() else 0

        # Calculate weighted total
        total_score = sum(scores[k] * weights[k] / 100 for k in weights)

        # Determine band
        band = _get_match_band(total_score, thresholds)

        # Get matching and conflicting attributes
        matching_attrs, conflicting_attrs = _get_matching_conflicting_attributes(scores, weights)

        # Create match record
        match = ReportMatch(
            lost_report_id=lost.id,
            found_report_id=found_report_id,
            config_version_id=active_config.id,
            total_score=total_score,
            score_name=scores["name"],
            score_description=scores["description"],
            score_category=scores["category"],
            score_location=scores["location"],
            score_color=scores["color"],
            score_brand=scores["brand"],
        )
        db.session.add(match)
        matches.append({
            "lost_report_id": lost.id,
            "found_report_id": found_report_id,
            "total_score": total_score,
            "score": total_score,
            "band": band,
            "matching_attributes": matching_attrs,
            "conflicting_attributes": conflicting_attrs,
            "scores": scores,
        })

    db.session.commit()

    return {
        "found_report_id": found_report_id,
        "matches_count": len(matches),
        "matches": matches,
        "config_version": active_config.version_name,
        "disclaimer": "AI-generated matches are suggestions only and do not establish ownership.",
    }, 200


@auth_bp.post("/matching/run/<int:report_id>")
@role_required(UserRole.ADMIN, UserRole.STAFF, UserRole.MODERATOR, UserRole.SUPERADMIN)
def run_matching_endpoint(report_id):
    """
    Run matching for a FOUND report against LOST reports.
    ADMIN, STAFF, MODERATOR, SUPERADMIN authorized.
    """
    result, status = _run_matching_for_report(report_id)
    return jsonify(result), status


# === Claims Endpoints ===

@auth_bp.get("/claims")
@login_required_custom
def list_claims():
    """
    List claims visible to the current user.
    STUDENT: their own claims
    MODERATOR/ADMIN/SUPERADMIN: all claims
    """
    user = current_user.profile

    if user.role in (UserRole.MODERATOR, UserRole.ADMIN, UserRole.SUPERADMIN):
        claims = Claim.query.all()
    else:
        claims = Claim.query.filter_by(claimant_id=user.id).all()

    claims_data = []
    for c in claims:
        report = c.report
        claimant = c.claimant
        reviewer = None
        if c.reviewer_id:
            reviewer = UserProfile.query.get(c.reviewer_id)

        claims_data.append({
            "id": c.id,
            "report_id": c.report_id,
            "claimant_id": c.claimant_id,
            "status": c.status.value,
            "claim_note": c.claim_note,
            "reviewer_id": c.reviewer_id,
            "reviewer_note": c.reviewer_note,
            "reviewed_at": c.reviewed_at.isoformat() if c.reviewed_at else None,
            "handover_at": c.handover_at.isoformat() if c.handover_at else None,
            "created_at": c.created_at.isoformat() if c.created_at else None,
            # Report details for display
            "report": {
                "id": report.id,
                "title": report.item_name,
                "type": report.report_type.value,
                "category": {
                    "name": report.category.name if report.category else "Unknown",
                    "color": report.category.color if report.category else "#666666"
                } if report.category else {"name": "Unknown", "color": "#666666"},
                "location": {
                    "name": report.location.name if report.location else "Unknown Location",
                    "building": {
                        "name": report.location.building.name if report.location and report.location.building else "Unknown Building"
                    } if report.location else {"name": "Unknown Building"}
                } if report.location else {"name": "Unknown Location", "building": {"name": "Unknown Building"}},
                "images": [img.file_path for img in report.images] if report.images else [],
                "reporter": {
                    "id": report.reporter_id,
                    "display_name": report.reporter.display_name if report.reporter else "Unknown",
                    "email": report.reporter.email if report.reporter else ""
                } if report.reporter else {"id": None, "display_name": "Unknown", "email": ""},
            },
            # Claimant details
            "claimant": {
                "id": claimant.id,
                "display_name": claimant.display_name,
                "email": claimant.email,
                "phone": claimant.phone,
                "avatar_url": claimant.avatar_url,
            },
            # Reviewer details (optional)
            "reviewer": {
                "id": reviewer.id,
                "display_name": reviewer.display_name,
                "email": reviewer.email,
            } if reviewer else None,
            # Ownership verification answer (only visible to claimant, reviewer, admins)
            "ownership_verification_answer": c.ownership_verification_answer,
        })

    return jsonify({
        "claims": claims_data
    }), 200


@auth_bp.post("/claims")
@login_required_custom
@csrf_protected
def create_claim():
    """
    Create a new claim on a FOUND report.
    STUDENT, STAFF, ADMIN, SUPERADMIN authorized.
    """
    data = request.get_json() or {}
    report_id = data.get("report_id")
    claim_note = data.get("claim_note", "")
    ownership_verification_answer = data.get("ownership_verification_answer", "")

    if not report_id:
        return jsonify({"message": "report_id is required"}), 400

    report = Report.query.get(report_id)
    if not report:
        return jsonify({"message": "Report not found"}), 404

    if report.report_type != "FOUND":
        return jsonify({"message": "Can only claim FOUND items"}), 400

    if report.status != ReportStatus.ACTIVE and report.status != ReportStatus.REPORTED:
        return jsonify({"message": "Report is not available for claiming"}), 400

    # Check if user already has a claim on this report
    existing = Claim.query.filter_by(report_id=report_id, claimant_id=current_user.profile.id).first()
    if existing:
        return jsonify({"message": "Already have a claim on this report"}), 400

    claim = Claim(
        report_id=report_id,
        claimant_id=current_user.profile.id,
        claim_note=claim_note,
        ownership_verification_answer=ownership_verification_answer,
        status=ClaimStatus.PENDING,
    )
    db.session.add(claim)
    db.session.commit()

    # Notify report owner (finder) that a claim was submitted
    if report.reporter_id and report.reporter_id != current_user.profile.id:
        notify(
            user_id=report.reporter_id,
            notification_type=NotificationType.CLAIM_SUBMITTED,
            title="New Claim Submitted",
            message=f"A claim has been submitted for your found item: {report.item_name}",
            claim_id=claim.id,
            report_id=report.id,
        )

    return jsonify({
        "message": "Claim created successfully",
        "claim": {
            "id": claim.id,
            "report_id": claim.report_id,
            "claimant_id": claim.claimant_id,
            "status": claim.status.value,
            "created_at": claim.created_at.isoformat() if claim.created_at else None,
        },
    }), 201


@auth_bp.get("/claims/<int:claim_id>")
@login_required_custom
def get_claim(claim_id):
    """
    Get a single claim detail.
    STUDENT: can only view their own claims
    MODERATOR/ADMIN/SUPERADMIN: can view all claims
    """
    claim = Claim.query.get(claim_id)
    if not claim:
        return jsonify({"message": "Claim not found"}), 404

    user = current_user.profile
    if user.role not in (UserRole.MODERATOR, UserRole.ADMIN, UserRole.SUPERADMIN):
        if claim.claimant_id != user.id:
            return jsonify({"message": "Not authorized to view this claim"}), 403

    report = claim.report
    claimant = claim.claimant
    reviewer = None
    if claim.reviewer_id:
        reviewer = UserProfile.query.get(claim.reviewer_id)

    # Get status history from report
    status_history = []
    for sh in report.status_history:
        status_history.append({
            "from_status": sh.from_status,
            "to_status": sh.to_status,
            "changed_by": sh.changed_by_id,
            "reason": sh.reason,
            "changed_at": sh.changed_at.isoformat() if sh.changed_at else None,
        })

    return jsonify({
        "claim": {
            "id": claim.id,
            "report_id": claim.report_id,
            "claimant_id": claim.claimant_id,
            "status": claim.status.value,
            "claim_note": claim.claim_note,
            "ownership_verification_answer": claim.ownership_verification_answer,
            "reviewer_id": claim.reviewer_id,
            "reviewer_note": claim.reviewer_note,
            "reviewed_at": claim.reviewed_at.isoformat() if claim.reviewed_at else None,
            "handover_at": claim.handover_at.isoformat() if claim.handover_at else None,
            "created_at": claim.created_at.isoformat() if claim.created_at else None,
            "report": {
                "id": report.id,
                "title": report.item_name,
                "type": report.report_type.value,
                "category": {
                    "name": report.category.name if report.category else "Unknown",
                    "color": report.category.color if report.category else "#666666"
                } if report.category else {"name": "Unknown", "color": "#666666"},
                "location": {
                    "name": report.location.name if report.location else "Unknown Location",
                    "building": {
                        "name": report.location.building.name if report.location and report.location.building else "Unknown Building"
                    } if report.location else {"name": "Unknown Building"}
                } if report.location else {"name": "Unknown Location", "building": {"name": "Unknown Building"}},
                "images": [img.file_path for img in report.images] if report.images else [],
                "reporter": {
                    "id": report.reporter_id,
                    "display_name": report.reporter.display_name if report.reporter else "Unknown",
                    "email": report.reporter.email if report.reporter else ""
                } if report.reporter else {"id": None, "display_name": "Unknown", "email": ""},
                "private_details": {
                    "identifying_marks": report.private_details.identifying_marks if report.private_details else None,
                    "purchase_proof_path": report.private_details.purchase_proof_path if report.private_details else None,
                    "secret_detail": report.private_details.secret_detail if report.private_details else None,
                } if report.private_details else None,
            },
            "claimant": {
                "id": claimant.id,
                "display_name": claimant.display_name,
                "email": claimant.email,
                "phone": claimant.phone,
                "avatar_url": claimant.avatar_url,
            },
            "reviewer": {
                "id": reviewer.id,
                "display_name": reviewer.display_name,
                "email": reviewer.email,
            } if reviewer else None,
            "status_history": status_history,
        }
    }), 200


@auth_bp.patch("/claims/<int:claim_id>")
@role_required(UserRole.MODERATOR, UserRole.ADMIN, UserRole.SUPERADMIN)
@csrf_protected
def update_claim(claim_id):
    """
    Update a claim (approve, reject, or mark as disputed).
    MODERATOR, ADMIN, SUPERADMIN authorized.
    When a claim is APPROVED, the linked FOUND report status is set to APPROVED
    and a ReportStatusHistory row is written.
    """
    claim = Claim.query.get(claim_id)
    if not claim:
        return jsonify({"message": "Claim not found"}), 404

    data = request.get_json() or {}
    new_status = data.get("status")

    if not new_status:
        return jsonify({"message": "status is required"}), 400

    if new_status not in [s.value for s in ClaimStatus]:
        return jsonify({"message": f"Invalid status. Valid values: {[s.value for s in ClaimStatus]}"}), 400

    claim.status = ClaimStatus(new_status)
    claim.reviewer_id = current_user.profile.id
    claim.reviewer_note = data.get("reviewer_note")
    claim.reviewed_at = datetime.now(UTC)

    if new_status == "APPROVED":
        claim.handover_at = datetime.now(UTC)
        # Update linked report status to APPROVED and create history entry
        report = claim.report
        old_status = report.status
        # Only transition if valid per VALID_STATUS_TRANSITIONS
        from app.api.v1.reports import VALID_STATUS_TRANSITIONS
        allowed_targets = VALID_STATUS_TRANSITIONS.get(old_status, set())
        if ReportStatus.APPROVED in allowed_targets:
            report.status = ReportStatus.APPROVED
            status_history = ReportStatusHistory(
                report_id=report.id,
                from_status=old_status.value,
                to_status=ReportStatus.APPROVED.value,
                changed_by_id=current_user.profile.id,
                reason="Claim approved - item verified",
            )
            db.session.add(status_history)
        # If transition not allowed, leave report status as-is (e.g., already RETURNED)

    db.session.commit()

    # Notify claimant of claim status change
    if new_status == "APPROVED":
        notify(
            user_id=claim.claimant_id,
            notification_type=NotificationType.CLAIM_APPROVED,
            title="Claim Approved",
            message=f"Your claim for '{claim.report.item_name}' has been approved. You can now arrange handover.",
            claim_id=claim.id,
            report_id=claim.report_id,
        )
    elif new_status == "REJECTED":
        notify(
            user_id=claim.claimant_id,
            notification_type=NotificationType.CLAIM_REJECTED,
            title="Claim Rejected",
            message=f"Your claim for '{claim.report.item_name}' was rejected. Reason: {data.get('reviewer_note', 'No reason provided')}",
            claim_id=claim.id,
            report_id=claim.report_id,
        )
    elif new_status == "DISPUTED":
        notify(
            user_id=claim.claimant_id,
            notification_type=NotificationType.CLAIM_DISPUTED,
            title="Claim Disputed",
            message=f"Your claim for '{claim.report.item_name}' has been marked as disputed. Contact support for assistance.",
            claim_id=claim.id,
            report_id=claim.report_id,
        )

    return jsonify({
        "message": "Claim updated",
        "claim": {
            "id": claim.id,
            "status": claim.status.value,
            "reviewed_at": claim.reviewed_at.isoformat() if claim.reviewed_at else None,
            "handover_at": claim.handover_at.isoformat() if claim.handover_at else None,
        },
    }), 200


@auth_bp.post("/claims/<int:claim_id>/handover")
@role_required(UserRole.MODERATOR, UserRole.ADMIN, UserRole.SUPERADMIN)
@csrf_protected
def create_handover(claim_id):
    """
    Generate a QR handover token for an approved claim.
    MODERATOR, ADMIN, SUPERADMIN authorized.
    Returns a plaintext token (only time it's shown) and stores hash.
    Token valid for 24 hours, single-use.
    """
    claim = Claim.query.get(claim_id)
    if not claim:
        return jsonify({"message": "Claim not found"}), 404

    if claim.status != ClaimStatus.APPROVED:
        return jsonify({"message": "Claim must be APPROVED before generating handover token"}), 400

    # Check if handover already exists for this claim
    existing_handover = Handover.query.filter_by(claim_id=claim_id).first()
    if existing_handover:
        if existing_handover.status == HandoverStatus.CONFIRMED:
            return jsonify({"message": "Handover already completed"}), 400
        if existing_handover.status == HandoverStatus.PENDING and not existing_handover.is_expired():
            return jsonify({"message": "Active handover token already exists", "expires_at": existing_handover.expires_at.isoformat()}), 400
        # If expired or failed, allow creating a new one

    # Generate token and create handover record
    token = Handover.generate_token()
    expires_at = datetime.now(UTC) + timedelta(hours=24)
    token_hash = Handover.hash_token(token)

    handover = Handover(
        claim_id=claim_id,
        token_hash=token_hash,
        expires_at=expires_at,
        status=HandoverStatus.PENDING,
    )
    db.session.add(handover)
    db.session.commit()

    return jsonify({
        "message": "Handover token generated",
        "token": token,  # Only returned once - must be shown in QR code immediately
        "expires_at": expires_at.isoformat(),
    }), 201


@auth_bp.post("/handover/confirm")
@csrf_protected
def confirm_handover():
    """
    Confirm handover using QR token.
    Student or finder scans QR and submits token.
    Validates token, marks handover CONFIRMED, updates claim and report to RETURNED.
    """
    data = request.get_json() or {}
    token = data.get("token")

    if not token:
        return jsonify({"message": "token is required"}), 400

    # Hash the submitted token and query directly by hash for O(1) lookup
    token_hash = Handover.hash_token(token)
    handover = Handover.query.filter_by(token_hash=token_hash).first()

    if not handover:
        return jsonify({"message": "Invalid token"}), 400

    # Check token status
    if handover.status == HandoverStatus.CONFIRMED:
        return jsonify({"message": "Handover already completed"}), 400

    if handover.status == HandoverStatus.EXPIRED or handover.is_expired():
        handover.status = HandoverStatus.EXPIRED
        db.session.commit()
        return jsonify({"message": "Handover token has expired"}), 400

    if handover.status != HandoverStatus.PENDING:
        return jsonify({"message": "Invalid or used token"}), 400

    # Verify user is authorized (claimant or finder/reporter)
    claim = handover.claim
    if not claim:
        return jsonify({"message": "Associated claim not found"}), 400

    current_profile_id = current_user.profile.id if current_user.is_authenticated else None
    is_claimant = claim.claimant_id == current_profile_id
    is_reporter = claim.report.reporter_id == current_profile_id
    is_reviewer = claim.reviewer_id == current_profile_id

    if not (is_claimant or is_reporter or is_reviewer):
        return jsonify({"message": "Not authorized to confirm this handover"}), 403

    # Confirm handover
    handover.status = HandoverStatus.CONFIRMED
    handover.confirmed_by_id = current_profile_id
    handover.confirmed_at = datetime.now(UTC)

    # Update claim
    claim.handover_at = datetime.now(UTC)

    # Update report to RETURNED
    report = claim.report
    old_status = report.status
    from app.api.v1.reports import VALID_STATUS_TRANSITIONS
    allowed_targets = VALID_STATUS_TRANSITIONS.get(old_status, set())
    if ReportStatus.RETURNED in allowed_targets:
        report.status = ReportStatus.RETURNED
        status_history = ReportStatusHistory(
            report_id=report.id,
            from_status=old_status.value,
            to_status=ReportStatus.RETURNED.value,
            changed_by_id=current_profile_id,
            reason="Handover confirmed - item returned",
        )
        db.session.add(status_history)

    db.session.commit()

    # Notify both finder and claimant of handover confirmation
    if claim.report.reporter_id:
        notify(
            user_id=claim.report.reporter_id,
            notification_type=NotificationType.HANDOVER_CONFIRMED,
            title="Handover Confirmed",
            message=f"Handover confirmed for '{report.item_name}'. The item has been returned to the claimant.",
            claim_id=claim.id,
            report_id=claim.report_id,
        )
    if claim.claimant_id:
        notify(
            user_id=claim.claimant_id,
            notification_type=NotificationType.HANDOVER_CONFIRMED,
            title="Handover Confirmed",
            message=f"Handover confirmed for '{report.item_name}'. You have received the item.",
            claim_id=claim.id,
            report_id=claim.report_id,
        )

    return jsonify({
        "message": "Handover confirmed successfully",
        "claim_id": claim.id,
        "report_id": report.id,
        "report_status": report.status.value,
        "confirmed_at": handover.confirmed_at.isoformat(),
    }), 200
