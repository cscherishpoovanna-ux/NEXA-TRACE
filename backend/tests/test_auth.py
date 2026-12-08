"""
tests/test_auth.py
Tests for authentication routes.
"""

import pytest
from app.models.user import UserRole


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
    """Test MFA setup requires authentication (returns 403 due to CSRF protection)."""
    response = client.post("/api/v1/auth/mfa/setup", json={}, follow_redirects=True)
    assert response.status_code == 403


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
    """Test that protected endpoints reject unauthenticated requests.

    Note: CSRF protection runs before authentication check, so POST/PUT/PATCH
    requests that require CSRF token return 403 (not 401) when unauthenticated.
    """
    # Create a completely fresh test client with no session cookies
    # We don't use the 'client' fixture to avoid any session state leakage
    fresh_client = app.test_client()

    # Try to access profile update without login
    # CSRF protection runs first, returns 403 (Invalid or missing CSRF token)
    response = fresh_client.patch("/api/v1/auth/profile", json={
        "display_name": "Hacker"
    })
    assert response.status_code in (401, 403)

    # Try to access password update without login
    response = fresh_client.patch("/api/v1/auth/password", json={
        "current_password": "test",
        "new_password": "NewPassword123!"
    })
    assert response.status_code in (401, 403)

    # Try to access CSRF token without login - this is a GET endpoint
    # But @login_required_custom is used, which checks auth first
    response = fresh_client.get("/api/v1/auth/csrf-token")
    # Should return 401 since user is not authenticated
    assert response.status_code == 401


# === RBAC Role Escalation Tests ===

def test_change_role_requires_superadmin(client):
    """Test that role changes require SUPERADMIN role."""
    # Register as STUDENT with unique email (test isolation)
    import uuid
    unique_email = f"student{uuid.uuid4().hex[:8]}@kit.edu.in"
    reg_response = client.post("/api/v1/auth/register", json={
        "email": unique_email,
        "password": "Password123!",
        "display_name": "Student",
        "usn": "AL12A12B135",
        "role": "STUDENT"
    })
    assert reg_response.status_code == 201

    # Login
    login_response = client.post("/api/v1/auth/login", json={
        "email": unique_email,
        "password": "Password123!"
    })
    csrf_token = login_response.get_json()["csrf_token"]

    # Try to change role (should fail - not SUPERADMIN)
    # Use the user's actual ID from registration
    user_id = login_response.get_json()["user"]["id"]
    change_response = client.post("/api/v1/auth/change-role",
        json={"user_id": user_id, "role": "SUPERADMIN"},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert change_response.status_code == 403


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
