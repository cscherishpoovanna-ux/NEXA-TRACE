"""
backend/app/api/v1/auth.py
Authentication routes: register, login, logout, me (profile), password reset.
Uses Flask-WTF CSRF, Flask-Login sessions, Flask-Limiter rate limiting.
"""

import logging
import re
import secrets
from datetime import UTC, datetime, timezone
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
from app.models.report import Claim, ClaimStatus, Report, ReportStatus, ReportType
from app.models.user import UserProfile, UserRole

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
            json_token = request.json.get("csrf_token") if request.json else None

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
    - KTU format: 2 digits + 2 letters + 3 digits + 2-3 letters (e.g., 21AL123ABC)
    - Karnataka TUEK format: 2 letters + 2 digits + letter + 2 digits + letter + 3 digits
      (e.g., AL12A12B123)
    """
    # KTU format: YYLLDDDCCC (2 digits, 2 letters, 3 digits, 2-3 letters)
    ktu_pattern = r"^[0-9]{2}[A-Z]{2}[0-9]{3}[A-Z]{2,3}$"
    # Karnataka format: LLDLLDLLD (2 letters, 2 digits, 1 letter, 2 digits, 1 letter, 3 digits)
    karnataka_pattern = r"^[A-Z]{2}[0-9]{2}[A-Z][0-9]{2}[A-Z][0-9]{3}$"

    return re.match(ktu_pattern, usn) is not None or re.match(karnataka_pattern, usn) is not None


# === API Routes ===

@auth_bp.post("/auth/register")
@limiter.limit("10/hour")
def register():
    """
    Register a new user.
    Returns user profile and sets session cookie with CSRF token.
    Rate limited to 10 per hour.
    """
    data = request.get_json() or {}
    email = data.get("email", "").lower().strip()
    password = data.get("password", "")
    display_name = data.get("display_name", "").strip()
    role = data.get("role")  # Optional, only for admin creation
    usn = data.get("usn")
    department = data.get("department")

    # Validation
    if not email or not validate_email(email):
        return jsonify({"message": "Valid email is required"}), 400

    if not password:
        return jsonify({"message": "Password is required"}), 400

    valid_pwd, pwd_msg = validate_password(password)
    if not valid_pwd:
        return jsonify({"message": pwd_msg}), 400

    if not display_name:
        return jsonify({"message": "Display name is required"}), 400

    if len(display_name) > 120:
        return jsonify({"message": "Display name must be 120 characters or less"}), 400

    # Role validation: Only STUDENT or STAFF can self-register
    # Admin roles (MODERATOR, ADMIN, SUPERADMIN) must be created via admin panel/seed
    allowed_self_register_roles = [UserRole.STUDENT.value, UserRole.STAFF.value]
    if role and role not in allowed_self_register_roles:
        return jsonify({
            "message": f"Invalid role specified. Allowed roles for self-registration: {', '.join(sorted(allowed_self_register_roles))}"
        }), 400

    # USN validation if provided
    if usn and not validate_usn(usn):
        return jsonify({
            "message": "USN must match format: KTU (e.g., 21AL123ABC) or Karnataka TUEK (e.g., AL12A12B123)"
        }), 400

    # Check if email already exists
    existing = UserProfile.query.filter_by(email=email).first()
    if existing:
        return jsonify({"message": "Email already registered"}), 409

    # Create user in a transaction
    try:
        # Create profile first
        profile = UserProfile(
            email=email,
            display_name=display_name,
            role=role or UserRole.STUDENT.value,
            usn=usn,
            department=department if role in [UserRole.STAFF.value, UserRole.MODERATOR.value, UserRole.ADMIN.value, UserRole.SUPERADMIN.value] else None,
            registration_approved=False,  # New registrations require admin approval
            is_active=True,  # Account is active but pending approval
        )
        db.session.add(profile)
        db.session.flush()  # Get the ID before creating auth_user

        # Create auth user
        auth_user = AuthUser(
            profile_id=profile.id,
            mfa_status=MFAStatus.DISABLED,
        )
        auth_user.set_password(password)
        db.session.add(auth_user)

        db.session.commit()

        # Generate session and CSRF token
        session_id = auth_user.generate_session()

        # Set session as permanent
        session.permanent = True
        session["user_id"] = auth_user.id
        session["session_id"] = session_id

        logger.info(f"User registered: {email} with role {role}")

        return jsonify({
            "message": "Registration successful",
            "user": {
                "id": profile.id,
                "email": profile.email,
                "display_name": profile.display_name,
                "role": profile.role,
                "usn": profile.usn,
                "department": profile.department,
                "is_active": profile.is_active,
                "created_at": profile.created_at.isoformat(),
                "updated_at": profile.updated_at.isoformat(),
            },
            "csrf_token": auth_user.csrf_token,
        }), 201

    except Exception as e:
        db.session.rollback()
        logger.error(f"Registration failed for {email}: {e}")
        return jsonify({"message": "Registration failed. Please try again."}), 500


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

    # Check if account is locked
    if auth_user.account_locked_until and datetime.now(UTC) < auth_user.account_locked_until:
        remaining = int((auth_user.account_locked_until - datetime.now(UTC)).total_seconds() // 60)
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
                "role": profile.role,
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
            "role": profile.role,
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
        "role": profile.role,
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
            "role": auth_user.profile.role,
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
            "role": auth_user.profile.role,
            "usn": auth_user.profile.usn,
            "department": auth_user.profile.department,
            "is_active": auth_user.profile.is_active,
        },
        "mfa_required": False,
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
            "role": profile.role,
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

    logger.info(f"Registration approved: {profile.email} by {current_user.profile.email}")

    return jsonify({
        "message": "Registration approved successfully",
        "user": {
            "id": profile.id,
            "email": profile.email,
            "display_name": profile.display_name,
            "role": profile.role,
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

    logger.info(f"Registration rejected: {profile.email} by {current_user.profile.email} - {reason}")

    return jsonify({
        "message": "Registration rejected successfully",
        "user": {
            "id": profile.id,
            "email": profile.email,
            "display_name": profile.display_name,
            "role": profile.role,
            "registration_approved": profile.registration_approved,
            "registration_rejection_reason": profile.registration_rejection_reason,
        },
    }), 200


# === Matching Endpoints ===

@auth_bp.get("/matching")
@role_required("ADMIN", "STAFF", "MODERATOR", "SUPERADMIN")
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

    lost_reports = Report.query.filter_by(
        report_type=ReportType.LOST,
        status=ReportStatus.REPORTED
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
            "scores": scores,
        })

    db.session.commit()

    return {
        "found_report_id": found_report_id,
        "matches_count": len(matches),
        "matches": matches,
        "config_version": active_config.version_name,
    }, 200


@auth_bp.post("/matching/run/<int:report_id>")
@role_required("ADMIN", "STAFF", "MODERATOR", "SUPERADMIN")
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
    STAFF/MODERATOR/ADMIN: all claims
    """
    user = current_user.profile

    if user.role in ("STAFF", "MODERATOR", "ADMIN", "SUPERADMIN"):
        claims = Claim.query.all()
    else:
        claims = Claim.query.filter_by(claimant_id=user.id).all()

    return jsonify({
        "claims": [
            {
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
            }
            for c in claims
        ]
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
        status=ClaimStatus.PENDING,
    )
    db.session.add(claim)
    db.session.commit()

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


@auth_bp.patch("/claims/<int:claim_id>")
@role_required("STAFF", "MODERATOR", "ADMIN", "SUPERADMIN")
@csrf_protected
def update_claim(claim_id):
    """
    Update a claim (approve, reject, or mark as disputed).
    STAFF, MODERATOR, ADMIN, SUPERADMIN authorized.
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
    claim.reviewer_id = current_user.id
    claim.reviewer_note = data.get("reviewer_note")
    claim.reviewed_at = datetime.now(UTC)

    if new_status == "APPROVED":
        claim.handover_at = datetime.now(UTC)

    db.session.commit()

    return jsonify({
        "message": "Claim updated",
        "claim": {
            "id": claim.id,
            "status": claim.status.value,
            "reviewed_at": claim.reviewed_at.isoformat() if claim.reviewed_at else None,
            "handover_at": claim.handover_at.isoformat() if claim.handover_at else None,
        },
    }), 200
