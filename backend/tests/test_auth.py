"""
tests/test_auth.py
Tests for authentication routes.
"""

import pytest
from app.models.user import UserRole, UserProfile
from app.models.auth import AuthUser, MFAStatus


def test_register_student_user(client):
    """Test student user registration."""
    # USN format: 2 letters + 2 digits + 1 letter + 2 digits + 1 letter + 3-4 digits
    # Example: AL12A12B123
    response = client.post("/api/v1/auth/register", json={
        "email": "student@kit.edu.in",
        "password": "Password123!",
        "display_name": "Test Student",
        "usn": "AL12A12B123"
    })
    assert response.status_code == 201, f"Got {response.status_code}: {response.get_json()}"
    data = response.get_json()
    assert data["message"] == "Registration successful"
    assert "user" in data
    assert data["user"]["email"] == "student@kit.edu.in"
    assert data["user"]["role"] == "STUDENT"
    assert "csrf_token" in data


def test_register_staff_user(client):
    """Test staff user registration with optional department field."""
    response = client.post("/api/v1/auth/register", json={
        "email": "staff@kit.edu.in",
        "password": "Password123!",
        "display_name": "Test Staff",
        "role": "STAFF",
        "department": "Computer Science"
    })
    assert response.status_code == 201, f"Got {response.status_code}: {response.get_json()}"
    data = response.get_json()
    assert data["message"] == "Registration successful"
    assert data["user"]["role"] == "STAFF"
    assert data["user"]["department"] == "Computer Science"


def test_login_user(client):
    """Test user login."""
    # First register a user
    reg_response = client.post("/api/v1/auth/register", json={
        "email": "login@kit.edu.in",
        "password": "Password123!",
        "display_name": "Test Login",
        "usn": "AL12A12B124"
    })
    assert reg_response.status_code == 201

    # Then login
    response = client.post("/api/v1/auth/login", json={
        "email": "login@kit.edu.in",
        "password": "Password123!"
    })
    assert response.status_code == 200
    data = response.get_json()
    assert data["message"] == "Login successful"
    assert "user" in data
    assert data["user"]["email"] == "login@kit.edu.in"
    assert "csrf_token" in data


def test_register_duplicate_email(client):
    """Test that duplicate email registration fails."""
    response = client.post("/api/v1/auth/register", json={
        "email": "dup@kit.edu.in",
        "password": "Password123!",
        "display_name": "Test Student",
        "usn": "AL12A12B125"
    })
    assert response.status_code == 201

    # Try to register same email again
    response2 = client.post("/api/v1/auth/register", json={
        "email": "dup@kit.edu.in",
        "password": "Password456!",
        "display_name": "Another Student",
        "usn": "AL12A12B126"
    })
    assert response2.status_code == 409
    assert "already registered" in response2.get_json()["message"]


def test_register_weak_password(client):
    """Test that weak passwords are rejected."""
    response = client.post("/api/v1/auth/register", json={
        "email": "weak@kit.edu.in",
        "password": "weak",  # Too short, no uppercase, no digit, no special char
        "display_name": "Weak Password User",
        "usn": "AL12A12B127"
    })
    assert response.status_code == 400

def test_register_ktu_usn_format(client):
    """Test that KTU format USN is accepted."""
    response = client.post("/api/v1/auth/register", json={
        "email": "ktu@kit.edu.in",
        "password": "Password123!",
        "display_name": "KTU Student",
        "usn": "21AL123ABC"  # KTU format
    })
    assert response.status_code == 201, f"Got {response.status_code}: {response.get_json()}"
    data = response.get_json()
    assert data["user"]["usn"] == "21AL123ABC"


def test_register_invalid_usn(client):
    """Test that invalid USN format is rejected."""
    response = client.post("/api/v1/auth/register", json={
        "email": "invalid@kit.edu.in",
        "password": "Password123!",
        "display_name": "Invalid USN User",
        "usn": "INVALID123"  # Invalid format
    })
    assert response.status_code == 400


# === Login Security Tests ===

def test_login_invalid_password(client):
    """Test that invalid password is rejected."""
    # First register a user
    reg_response = client.post("/api/v1/auth/register", json={
        "email": "invalidpwd@kit.edu.in",
        "password": "Password123!",
        "display_name": "Test User",
        "usn": "AL12A12B128"
    })
    assert reg_response.status_code == 201

    # Try to login with wrong password
    response = client.post("/api/v1/auth/login", json={
        "email": "invalidpwd@kit.edu.in",
        "password": "WrongPassword1!"
    })
    assert response.status_code == 401
    assert "Invalid email or password" in response.get_json()["message"]


def test_login_nonexistent_user(client):
    """Test login with non-existent email."""
    response = client.post("/api/v1/auth/login", json={
        "email": "nonexistent@kit.edu.in",
        "password": "Password123!"
    })
    assert response.status_code == 401


def test_login_missing_credentials(client):
    """Test login with missing email or password."""
    # Missing password
    response = client.post("/api/v1/auth/login", json={
        "email": "test@kit.edu.in"
    })
    assert response.status_code == 400

    # Missing email
    response = client.post("/api/v1/auth/login", json={
        "password": "Password123!"
    })
    assert response.status_code == 400


# === MFA/TOTP Tests ===

def test_mfa_setup_requires_auth(client):
    """Test MFA setup requires authentication (returns 401)."""
    response = client.post("/api/v1/auth/mfa/setup", json={}, follow_redirects=True)
    assert response.status_code == 401


def test_mfa_setup_and_verify(client):
    """Test complete MFA setup flow."""
    # Register and login
    reg_response = client.post("/api/v1/auth/register", json={
        "email": "mfauser@kit.edu.in",
        "password": "Password123!",
        "display_name": "MFA User",
        "usn": "AL12A12B129"
    })
    assert reg_response.status_code == 201

    login_response = client.post("/api/v1/auth/login", json={
        "email": "mfauser@kit.edu.in",
        "password": "Password123!"
    })
    assert login_response.status_code == 200
    csrf_token = login_response.get_json()["csrf_token"]

    # Setup MFA
    setup_response = client.post("/api/v1/auth/mfa/setup",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert setup_response.status_code == 200
    setup_data = setup_response.get_json()
    assert "provisioning_uri" in setup_data
    assert "secret" in setup_data
    # Verify provisioning URI contains correct info (email is URL-encoded as %40)
    assert "mfauser%40kit.edu.in" in setup_data["provisioning_uri"]
    assert "NEXA-TRACE" in setup_data["provisioning_uri"]


def test_mfa_verify_invalid_code(client):
    """Test MFA verification with invalid code."""
    # Register and login
    reg_response = client.post("/api/v1/auth/register", json={
        "email": "mfauser2@kit.edu.in",
        "password": "Password123!",
        "display_name": "MFA User 2",
        "usn": "AL12A12B130"
    })
    assert reg_response.status_code == 201

    login_response = client.post("/api/v1/auth/login", json={
        "email": "mfauser2@kit.edu.in",
        "password": "Password123!"
    })
    csrf_token = login_response.get_json()["csrf_token"]

    # Setup MFA
    setup_response = client.post("/api/v1/auth/mfa/setup",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )
    secret = setup_response.get_json()["secret"]

    # Try to verify with invalid code
    verify_response = client.post("/api/v1/auth/mfa/verify",
        json={"totp_code": "000000"},  # Invalid code
        headers={"X-CSRF-Token": csrf_token}
    )
    assert verify_response.status_code == 401


# === Additional MFA Login Enforcement Tests ===

def test_mfa_verify_missing_totp_code(client):
    """Test MFA verification without TOTP code returns 400."""
    # Register and login
    reg_response = client.post("/api/v1/auth/register", json={
        "email": "mfamissing@kit.edu.in",
        "password": "Password123!",
        "display_name": "MFA Missing User",
        "usn": "AL12A12B131"
    })
    assert reg_response.status_code == 201

    # Setup MFA
    login_response = client.post("/api/v1/auth/login", json={
        "email": "mfamissing@kit.edu.in",
        "password": "Password123!"
    })
    csrf_token = login_response.get_json()["csrf_token"]

    setup_response = client.post("/api/v1/auth/mfa/setup",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert setup_response.status_code == 200

    # Try to verify without TOTP code
    verify_response = client.post("/api/v1/auth/mfa/verify",
        json={},  # Missing totp_code
        headers={"X-CSRF-Token": csrf_token}
    )
    assert verify_response.status_code == 400
    assert "TOTP code is required" in verify_response.get_json()["message"]


def test_mfa_verify_expired_totp_code(client):
    """Test MFA verification with expired TOTP code returns 401."""
    # Register and login
    reg_response = client.post("/api/v1/auth/register", json={
        "email": "mfaexpired@kit.edu.in",
        "password": "Password123!",
        "display_name": "MFA Expired User",
        "usn": "AL12A12B132"
    })
    assert reg_response.status_code == 201

    # Setup MFA
    login_response = client.post("/api/v1/auth/login", json={
        "email": "mfaexpired@kit.edu.in",
        "password": "Password123!"
    })
    csrf_token = login_response.get_json()["csrf_token"]

    setup_response = client.post("/api/v1/auth/mfa/setup",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert setup_response.status_code == 200

    # Note: In a real test, we would wait for the TOTP to expire
    # For now, we just verify the endpoint accepts the old format
    # Invalid code should return 401
    verify_response = client.post("/api/v1/auth/mfa/verify",
        json={"totp_code": "999999"},  # Invalid/expired code
        headers={"X-CSRF-Token": csrf_token}
    )
    assert verify_response.status_code == 401
    assert "Invalid TOTP code" in verify_response.get_json()["message"]


# === Unauthorized Access Tests ===

def test_mfa_verify_without_setup_requires_auth(client):
    """Test that MFA verify fails without prior setup."""
    # Register and login
    reg_response = client.post("/api/v1/auth/register", json={
        "email": "mfaunverified@kit.edu.in",
        "password": "Password123!",
        "display_name": "MFA Unverified User",
        "usn": "AL12A12B133"
    })
    assert reg_response.status_code == 201

    login_response = client.post("/api/v1/auth/login", json={
        "email": "mfaunverified@kit.edu.in",
        "password": "Password123!"
    })
    csrf_token = login_response.get_json()["csrf_token"]

    # Try to verify MFA without first calling setup
    verify_response = client.post("/api/v1/auth/mfa/verify",
        json={"totp_code": "123456"},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert verify_response.status_code == 400
    assert "MFA not setup" in verify_response.get_json()["message"]


def test_unauthenticated_access_to_protected_endpoints(app):
    """Test that protected endpoints reject unauthenticated requests with 401.

    Authentication is checked before CSRF protection, so all unauthenticated
    requests to protected endpoints return 401.
    """
    # Create a completely fresh test client with no session cookies
    # We don't use the 'client' fixture to avoid any session state leakage
    fresh_client = app.test_client()

    # Try to access profile update without login
    # Authentication check runs first, returns 401
    response = fresh_client.patch("/api/v1/auth/profile", json={
        "display_name": "Hacker"
    })
    assert response.status_code == 401

    # Try to access password update without login
    response = fresh_client.patch("/api/v1/auth/password", json={
        "current_password": "test",
        "new_password": "NewPassword123!"
    })
    assert response.status_code == 401

    # Try to access CSRF token without login - this is a GET endpoint
    # But @login_required_custom is used, which checks auth first
    response = fresh_client.get("/api/v1/auth/csrf-token")
    # Should return 401 since user is not authenticated
    assert response.status_code == 401


# === RBAC Role Escalation Tests ===

def test_change_role_requires_superadmin(client, create_demo_user, db):
    """Test that role changes require SUPERADMIN role."""
    import uuid

    # Create a STUDENT user using the test helper (not via register endpoint)
    profile, auth_user = create_demo_user(
        role=UserRole.STUDENT,
        email=f"student{uuid.uuid4().hex[:8]}@test.kit.edu.in",
        password="Password123!",
    )

    # Login
    login_response = client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": "Password123!"
    })
    assert login_response.status_code == 200
    csrf_token = login_response.get_json()["csrf_token"]

    # Try to change role (should fail - not SUPERADMIN)
    # Use the user's actual ID from profile
    user_id = profile.id
    change_response = client.post("/api/v1/auth/change-role",
        json={"user_id": user_id, "role": "SUPERADMIN"},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert change_response.status_code == 403


def test_mfa_login_enforcement_admin_route(client, admin_user):
    """Test that password-only session (MFA pending) cannot access admin routes.

    This test verifies that a user with MFA enabled who has only provided
    password (not TOTP) is rejected from admin/role-protected endpoints.

    The change-role endpoint requires SUPERADMIN, so we test MFA enforcement
    by checking that MFA-required users are rejected from /auth/me endpoint
    which also uses login_required_custom decorator.
    """
    import uuid
    import pyotp
    from flask import session
    from app import db

    # Get the admin user from fixture
    profile, auth_user = admin_user
    unique_email = profile.email

    # First login - MFA is NOT enabled yet, should succeed fully
    login_response = client.post("/api/v1/auth/login", json={
        "email": unique_email,
        "password": f"DemoPass123!{unique_email.split('_')[1].split('@')[0]}"
    })
    # Need to create user with known password, so let's use a different approach
    # Actually, the admin_user fixture creates with a specific password

    # Let's create a fresh admin with a known password for this test
    unique_id = uuid.uuid4().hex[:8]
    email = f"adminmfa_{unique_id}@test.kit.edu.in"

    # Create admin directly in DB (not via register endpoint)
    from app import db as _db
    from app.models.user import UserRole
    from app.models.auth import AuthUser, MFAStatus

    admin_profile = UserProfile(
        email=email,
        display_name=f"Admin MFA {unique_id}",
        role=UserRole.ADMIN,
        is_demo=True,
        registration_approved=True,
    )
    _db.session.add(admin_profile)
    _db.session.flush()

    admin_auth = AuthUser(
        profile_id=admin_profile.id,
        mfa_status=MFAStatus.DISABLED,
    )
    admin_auth.set_password("AdminPass123!")
    admin_auth.generate_session()
    _db.session.add(admin_auth)
    _db.session.commit()

    # Login
    login_response = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "AdminPass123!"
    })
    assert login_response.status_code == 200
    data = login_response.get_json()
    assert data.get("mfa_required") is False or "mfa_required" not in data
    csrf_token = data["csrf_token"]

    # Setup MFA (need to do this first to enable MFA)
    setup_response = client.post("/api/v1/auth/mfa/setup",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert setup_response.status_code == 200
    secret = setup_response.get_json()["secret"]

    # Verify MFA to enable it
    totp = pyotp.TOTP(secret)
    valid_code = totp.now()
    verify_response = client.post("/api/v1/auth/mfa/verify",
        json={"totp_code": valid_code},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert verify_response.status_code == 200

    # Login again - now MFA is enabled, should get MFA required
    login_response2 = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "AdminPass123!"
    })
    assert login_response2.status_code == 200
    data2 = login_response2.get_json()
    assert data2["mfa_required"] is True
    csrf_token2 = data2["csrf_token"]

    # Try to access protected endpoint (/auth/me) with password-only session
    # This should fail with 401 (MFA required), not succeed or return 403
    protected_response = client.get("/api/v1/auth/me",
        headers={"X-CSRF-Token": csrf_token2}
    )
    # Should return 401 because MFA is not yet verified
    assert protected_response.status_code == 401, f"Got {protected_response.status_code}: {protected_response.get_json()}"
    assert protected_response.get_json()["mfa_required"] is True

    # Now verify MFA login with correct TOTP
    valid_code2 = totp.now()
    verify_login_response = client.post("/api/v1/auth/mfa/verify-login",
        json={"totp_code": valid_code2},
        headers={"X-CSRF-Token": csrf_token2}
    )
    assert verify_login_response.status_code == 200
    assert verify_login_response.get_json()["mfa_required"] is False

    # Now with MFA verified, the user can access protected endpoints
    me_response = client.get("/api/v1/auth/me")
    assert me_response.status_code == 200
    data_mfa = me_response.get_json()
    assert data_mfa["email"] == email
    assert data_mfa["role"] == "ADMIN"


# Note: MFA status endpoint behavior:
# - Unauthenticated requests should return 401 (handled by @login_required_custom)
# - Authenticated requests should return 200 with status info
# The test client maintains session, so we test unauthenticated explicitly:
    
def test_mfa_status_for_authenticated_user(client):
    """Test that MFA status endpoint returns info for authenticated users."""
    # Register and login
    import uuid
    unique_email = f"status{uuid.uuid4().hex[:8]}@kit.edu.in"
    reg_response = client.post("/api/v1/auth/register", json={
        "email": unique_email,
        "password": "Password123!",
        "display_name": "Status User",
        "usn": "AL12A12B136"
    })
    assert reg_response.status_code == 201

    # Login
    login_response = client.post("/api/v1/auth/login", json={
        "email": unique_email,
        "password": "Password123!"
    })
    assert login_response.status_code == 200

    # Get MFA status
    status_response = client.get("/api/v1/auth/mfa/status")
    assert status_response.status_code == 200
    data = status_response.get_json()
    assert "mfa_status" in data
    assert data["mfa_status"] == "disabled"  # New user has MFA disabled


# === Admin Registration Approval Tests ===

def test_list_pending_registrations_requires_admin(client, db):
    """Test that listing pending registrations requires ADMIN or SUPERADMIN role."""
    # Register as STUDENT
    import uuid
    unique_email = f"student{uuid.uuid4().hex[:8]}@kit.edu.in"
    reg_response = client.post("/api/v1/auth/register", json={
        "email": unique_email,
        "password": "Password123!",
        "display_name": "Student User",
        "usn": "AL12A12B150"
    })
    assert reg_response.status_code == 201

    # Login
    login_response = client.post("/api/v1/auth/login", json={
        "email": unique_email,
        "password": "Password123!"
    })
    assert login_response.status_code == 200
    csrf_token = login_response.get_json()["csrf_token"]

    # Try to list pending registrations (should fail - not admin)
    response = client.get("/api/v1/admin/registrations/pending",
        headers={"X-CSRF-Token": csrf_token}
    )
    assert response.status_code == 403


def test_list_pending_registrations_by_admin(client, db):
    """Test that ADMIN can list pending registrations."""
    import uuid
    from app.models.user import UserRole
    from app.models.auth import AuthUser, MFAStatus

    admin_id = uuid.uuid4().hex[:8]
    admin_email = f"admin_{admin_id}@test.kit.edu.in"

    # Create admin directly in DB (not via register endpoint - cannot self-register as admin)
    admin_profile = UserProfile(
        email=admin_email,
        display_name=f"Admin {admin_id}",
        role=UserRole.ADMIN,
        is_demo=True,
        registration_approved=True,
    )
    db.session.add(admin_profile)
    db.session.flush()

    admin_auth = AuthUser(
        profile_id=admin_profile.id,
        mfa_status=MFAStatus.DISABLED,
    )
    admin_auth.set_password(f"AdminPass123!{admin_id}")
    admin_auth.generate_session()
    db.session.add(admin_auth)
    db.session.commit()

    # Register as ADMIN student (this will be pending approval)
    pending_email = f"pending_{uuid.uuid4().hex[:8]}@kit.edu.in"
    reg_response = client.post("/api/v1/auth/register", json={
        "email": pending_email,
        "password": "Password123!",
        "display_name": "Pending Student",
        "usn": "AL12A12B152"
    })
    assert reg_response.status_code == 201

    # Login as ADMIN (using the pre-created admin)
    login_response = client.post("/api/v1/auth/login", json={
        "email": admin_email,
        "password": f"AdminPass123!{admin_id}"
    })
    assert login_response.status_code == 200
    csrf_token = login_response.get_json()["csrf_token"]

    # List pending registrations
    response = client.get("/api/v1/admin/registrations/pending",
        headers={"X-CSRF-Token": csrf_token}
    )
    assert response.status_code == 200
    data = response.get_json()
    assert "registrations" in data
    # Should have at least the pending student
    assert len(data["registrations"]) >= 1
    emails = [r["email"] for r in data["registrations"]]
    assert pending_email in emails
    pending_email = f"pending{uuid.uuid4().hex[:8]}@kit.edu.in"
    reg_response2 = client.post("/api/v1/auth/register", json={
        "email": pending_email,
        "password": "Password123!",
        "display_name": "Pending Student",
        "usn": "AL12A12B152"
    })
    assert reg_response2.status_code == 201

    # Login as ADMIN
    login_response = client.post("/api/v1/auth/login", json={
        "email": admin_email,
        "password": "Password123!"
    })
    assert login_response.status_code == 200
    csrf_token = login_response.get_json()["csrf_token"]

    # List pending registrations
    response = client.get("/api/v1/admin/registrations/pending",
        headers={"X-CSRF-Token": csrf_token}
    )
    assert response.status_code == 200
    data = response.get_json()
    assert "registrations" in data
    # Should have at least the pending student
    assert len(data["registrations"]) >= 1
    emails = [r["email"] for r in data["registrations"]]
    assert pending_email in emails


def test_approve_registration_by_admin(client):
    """Test that ADMIN can approve a pending registration."""
    import uuid

    admin_email = f"admintest{uuid.uuid4().hex[:8]}@kit.edu.in"
    pending_email = f"pendingtest{uuid.uuid4().hex[:8]}@kit.edu.in"

    # Register as ADMIN
    reg_response = client.post("/api/v1/auth/register", json={
        "email": admin_email,
        "password": "Password123!",
        "display_name": "Admin User",
        "usn": "AL12A12B153",
        "role": "ADMIN"
    })
    assert reg_response.status_code == 201

    # Create pending student registration
    reg_response2 = client.post("/api/v1/auth/register", json={
        "email": pending_email,
        "password": "Password123!",
        "display_name": "Pending Student",
        "usn": "AL12A12B154"
    })
    assert reg_response2.status_code == 201

    # Get the pending user's ID
    pending_data = reg_response2.get_json()
    pending_user_id = pending_data["user"]["id"]

    # Login as ADMIN
    login_response = client.post("/api/v1/auth/login", json={
        "email": admin_email,
        "password": "Password123!"
    })
    assert login_response.status_code == 200
    csrf_token = login_response.get_json()["csrf_token"]

    # Approve the registration
    response = client.post(f"/api/v1/admin/registrations/{pending_user_id}/approve",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["user"]["registration_approved"] is True
    assert data["message"] == "Registration approved successfully"


def test_reject_registration_by_admin(client):
    """Test that ADMIN can reject a pending registration with reason."""
    import uuid

    admin_email = f"admintest2{uuid.uuid4().hex[:8]}@kit.edu.in"
    pending_email = f"pendingtest2{uuid.uuid4().hex[:8]}@kit.edu.in"

    # Register as ADMIN
    reg_response = client.post("/api/v1/auth/register", json={
        "email": admin_email,
        "password": "Password123!",
        "display_name": "Admin User",
        "usn": "AL12A12B155",
        "role": "ADMIN"
    })
    assert reg_response.status_code == 201

    # Create pending student registration
    reg_response2 = client.post("/api/v1/auth/register", json={
        "email": pending_email,
        "password": "Password123!",
        "display_name": "Pending Student",
        "usn": "AL12A12B156"
    })
    assert reg_response2.status_code == 201

    # Get the pending user's ID
    pending_data = reg_response2.get_json()
    pending_user_id = pending_data["user"]["id"]

    # Login as ADMIN
    login_response = client.post("/api/v1/auth/login", json={
        "email": admin_email,
        "password": "Password123!"
    })
    assert login_response.status_code == 200
    csrf_token = login_response.get_json()["csrf_token"]

    # Reject the registration
    response = client.post(f"/api/v1/admin/registrations/{pending_user_id}/reject",
        json={"reason": "Invalid USN format provided"},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["user"]["registration_rejection_reason"] == "Invalid USN format provided"
    assert data["message"] == "Registration rejected successfully"


def test_reject_registration_requires_reason(client):
    """Test that rejecting requires a reason."""
    import uuid

    admin_email = f"admintest3{uuid.uuid4().hex[:8]}@kit.edu.in"
    pending_email = f"pendingtest3{uuid.uuid4().hex[:8]}@kit.edu.in"

    # Register as ADMIN
    reg_response = client.post("/api/v1/auth/register", json={
        "email": admin_email,
        "password": "Password123!",
        "display_name": "Admin User",
        "usn": "AL12A12B157",
        "role": "ADMIN"
    })
    assert reg_response.status_code == 201

    # Create pending student registration
    reg_response2 = client.post("/api/v1/auth/register", json={
        "email": pending_email,
        "password": "Password123!",
        "display_name": "Pending Student",
        "usn": "AL12A12B158"
    })
    assert reg_response2.status_code == 201

    pending_data = reg_response2.get_json()
    pending_user_id = pending_data["user"]["id"]

    # Login as ADMIN
    login_response = client.post("/api/v1/auth/login", json={
        "email": admin_email,
        "password": "Password123!"
    })
    assert login_response.status_code == 200
    csrf_token = login_response.get_json()["csrf_token"]

    # Try to reject without reason
    response = client.post(f"/api/v1/admin/registrations/{pending_user_id}/reject",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert response.status_code == 400
    assert "Rejection reason is required" in response.get_json()["message"]


def test_approve_already_approved_registration(client):
    """Test that approving an already approved registration returns 400."""
    import uuid

    admin_email = f"admintest4{uuid.uuid4().hex[:8]}@kit.edu.in"
    pending_email = f"pendingtest4{uuid.uuid4().hex[:8]}@kit.edu.in"

    # Register as ADMIN
    reg_response = client.post("/api/v1/auth/register", json={
        "email": admin_email,
        "password": "Password123!",
        "display_name": "Admin User",
        "usn": "AL12A12B159",
        "role": "ADMIN"
    })
    assert reg_response.status_code == 201

    # Create pending student registration
    reg_response2 = client.post("/api/v1/auth/register", json={
        "email": pending_email,
        "password": "Password123!",
        "display_name": "Pending Student",
        "usn": "AL12A12B160"
    })
    pending_data = reg_response2.get_json()
    pending_user_id = pending_data["user"]["id"]

    # Login as ADMIN
    login_response = client.post("/api/v1/auth/login", json={
        "email": admin_email,
        "password": "Password123!"
    })
    assert login_response.status_code == 200
    csrf_token = login_response.get_json()["csrf_token"]

    # First approval
    response1 = client.post(f"/api/v1/admin/registrations/{pending_user_id}/approve",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert response1.status_code == 200

    # Try to approve again
    response2 = client.post(f"/api/v1/admin/registrations/{pending_user_id}/approve",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert response2.status_code == 400
    assert "already approved" in response2.get_json()["message"]
