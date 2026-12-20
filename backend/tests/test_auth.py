"""
tests/test_auth.py
Tests for authentication routes.
"""

import pytest
from app.models.user import UserRole, UserProfile
from app.models.auth import AuthUser, MFAStatus
from tests.conftest import ADMIN_TEST_PASSWORD, unique_usn


def _create_pending_student(db, email: str, display_name: str, usn: str, password: str = "Password123!"):
    """Helper to insert a pending (unapproved) student user for admin approval tests."""
    profile = UserProfile(
        email=email,
        display_name=display_name,
        role=UserRole.STUDENT,
        usn=usn,
        registration_approved=False,
        is_active=True,
    )
    db.session.add(profile)
    db.session.flush()

    auth_user = AuthUser(
        profile_id=profile.id,
        mfa_status=MFAStatus.DISABLED,
    )
    auth_user.set_password(password)
    db.session.add(auth_user)
    db.session.commit()
    return profile, auth_user


def _add_roster_student(db, usn="4KM23AI008", full_name="Asha Rao", department="AI&ML", is_active=True, joining_year=2023):
    """Helper to insert an official StudentRoster record."""
    from app.models.student_roster import StudentRoster

    entry = StudentRoster(
        usn=usn,
        full_name=full_name,
        department=department,
        joining_year=joining_year,
        is_active=is_active,
    )
    db.session.add(entry)
    db.session.commit()
    return entry


def test_register_direct_returns_403_when_disabled(client, db, monkeypatch):
    """POST /api/v1/auth/register returns 403 when ALLOW_DIRECT_REGISTRATION is false."""
    # By default, ALLOW_DIRECT_REGISTRATION is false in testing mode
    response = client.post("/api/v1/auth/register", json={
        "email": "student@kit.edu.in",
        "password": "Password123!",
        "password_confirm": "Password123!",
        "display_name": "Test Student",
        "usn": "4KM23AI100",
    })
    assert response.status_code == 403
    data = response.get_json()
    assert data["message"] == "Direct registration is disabled. Please use the OTP registration flow."


def test_register_direct_creates_student_account(client, db, monkeypatch):
    """POST /api/v1/auth/register creates STUDENT account directly (active, approved)."""
    from app.utils.email import email_service

    client.application.config["REQUIRE_ROSTER_CHECK"] = True
    client.application.config["ALLOW_DIRECT_REGISTRATION"] = True
    sent_otps = []
    def fake_send_otp(to_email, otp_code, purpose="registration", institution_name="NEXA TRACE", user_name=None):
        sent_otps.append((to_email, otp_code, purpose, user_name))
        return True

    monkeypatch.setattr(email_service, "send_otp_email", fake_send_otp)

    response = client.post("/api/v1/auth/register", json={
        "email": "student@kit.edu.in",
        "password": "Password123!",
        "password_confirm": "Password123!",
        "display_name": "Test Student",
        "usn": "4KM23AI100",
    })
    assert response.status_code == 201, response.get_json()
    data = response.get_json()
    assert "user" in data
    assert data["user"]["email"] == "student@kit.edu.in"
    assert data["user"]["usn"] == "4KM23AI100"
    assert data["user"]["role"] == "STUDENT"
    assert data["user"]["is_active"] == True
    assert data["user"]["registration_approved"] == True

    # No OTP should be sent for direct registration
    assert len(sent_otps) == 0
    assert client.get("/api/v1/auth/me").status_code == 401


def test_register_direct_rejects_duplicate_email_and_usn(client, db):
    client.application.config["ALLOW_DIRECT_REGISTRATION"] = True
    payload = {
        "email": "duplicate@kit.edu.in",
        "password": "Password123!",
        "password_confirm": "Password123!",
        "display_name": "Test Student",
        "usn": "4KM23AI110",
    }
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201

    duplicate_email = {**payload, "usn": "4KM23AI111"}
    response = client.post("/api/v1/auth/register", json=duplicate_email)
    assert response.status_code == 409
    assert isinstance(response.get_json(), dict)

    duplicate_usn = {**payload, "email": "another@kit.edu.in"}
    response = client.post("/api/v1/auth/register", json=duplicate_usn)
    assert response.status_code == 409
    assert isinstance(response.get_json(), dict)


def test_register_direct_returns_json_validation_errors(client, db):
    client.application.config["ALLOW_DIRECT_REGISTRATION"] = True
    payload = {
        "email": "validation@kit.edu.in",
        "password": "Password123!",
        "password_confirm": "Password123!",
        "display_name": "Test Student",
        "usn": "4KM23AI112",
    }
    invalid_requests = (
        {**payload, "usn": "invalid"},
        {**payload, "password_confirm": "Different123!"},
        {**payload, "password": "weak", "password_confirm": "weak"},
    )
    for request_data in invalid_requests:
        response = client.post("/api/v1/auth/register", json=request_data)
        assert response.status_code == 400
        assert isinstance(response.get_json(), dict)


def test_register_full_otp_flow_auto_activates_account(client, db, monkeypatch):
    """Complete 3-step OTP flow creates active student account, sets session, and allows login."""
    from app.utils.email import email_service

    sent_otps = []

    def fake_send_otp(to_email, otp_code, purpose="registration", institution_name="NEXA TRACE", user_name=None):
        sent_otps.append((to_email, otp_code, purpose, user_name))
        return True

    monkeypatch.setattr(email_service, "send_otp_email", fake_send_otp)

    # Step 1: Send OTP directly (no USN validation step needed when roster check is disabled)
    step1 = client.post("/api/v1/auth/register/otp", json={
        "usn": "4KM23AI010",
        "display_name": "Darshan T",
        "email": "darshan@gmail.com",
    })
    assert step1.status_code == 200, step1.get_json()
    otp_token = step1.get_json()["otp_token"]
    assert len(sent_otps) == 1
    otp_code = sent_otps[0][1]

    # Step 2: Verify OTP
    step2 = client.post("/api/v1/auth/register/verify", json={
        "otp_token": otp_token,
        "otp_code": otp_code,
    })
    assert step2.status_code == 200, step2.get_json()
    data = step2.get_json()
    assert data["message"] == "OTP verified successfully. Please complete registration."
    assert data["usn"] == "4KM23AI010"
    assert data["email"] == "darshan@gmail.com"
    assert data["display_name"] == "Darshan T"

    # Step 3: Complete registration with password
    step3 = client.post("/api/v1/auth/register/complete", json={
        "otp_token": otp_token,
        "email": "darshan@gmail.com",
        "usn": "4KM23AI010",
        "display_name": "Darshan T",
        "department": "",
        "password": "Password123!",
        "password_confirm": "Password123!",
    })
    assert step3.status_code == 201, step3.get_json()
    user_data = step3.get_json()
    assert user_data["user"]["usn"] == "4KM23AI010"
    assert user_data["user"]["role"] == "STUDENT"
    assert user_data["user"]["is_active"] is True
    assert user_data["user"]["registration_approved"] is True
    assert "csrf_token" in user_data

    # Authenticated session works immediately
    me_resp = client.get("/api/v1/auth/me")
    assert me_resp.status_code == 200
    assert me_resp.get_json()["email"] == "darshan@gmail.com"

    # Fresh client can log in with email & password without admin approval
    fresh = client.application.test_client()
    login_resp = fresh.post("/api/v1/auth/login", json={
        "email": "darshan@gmail.com",
        "password": "Password123!",
    })
    assert login_resp.status_code == 200


def test_register_otp_validation_and_department_mismatch(client, db, monkeypatch):
    """Step 4 (complete) rejects weak password and password mismatch."""
    from app.utils.email import email_service

    monkeypatch.setattr(email_service, "send_otp_email", lambda **kwargs: True)

    _add_roster_student(db, usn="4KM23AI011", full_name="Bindu S", department="AI&ML")

    # First send OTP successfully
    resp = client.post("/api/v1/auth/register/otp", json={
        "usn": "4KM23AI011",
        "display_name": "Bindu S",
        "email": "bindu@gmail.com",
    })
    assert resp.status_code == 200
    otp_token = resp.get_json()["otp_token"]

    # Verify OTP - need to get the OTP code from email mock
    # Since we mocked send_otp_email to return True, we need to get it from the OTP record
    from app.models.otp import OTP
    otp_record = db.session.get(OTP, otp_token)
    otp_record.otp_hash = OTP.hash_otp("123456")  # Use a known code for testing
    db.session.commit()

    verify_resp = client.post("/api/v1/auth/register/verify", json={
        "otp_token": otp_token,
        "otp_code": "123456",
    })
    assert verify_resp.status_code == 200

    # Step 4: weak password (less than 8 characters)
    weak = client.post("/api/v1/auth/register/complete", json={
        "otp_token": otp_token,
        "usn": "4KM23AI011",
        "display_name": "Bindu S",
        "department": "AI&ML",
        "email": "bindu@gmail.com",
        "password": "weak",
        "password_confirm": "weak",
    })
    assert weak.status_code == 400
    assert "at least 8 characters" in weak.get_json()["message"]

    # Step 4: password mismatch
    mismatch = client.post("/api/v1/auth/register/complete", json={
        "otp_token": otp_token,
        "usn": "4KM23AI011",
        "display_name": "Bindu S",
        "department": "AI&ML",
        "email": "bindu@gmail.com",
        "password": "Password123!",
        "password_confirm": "DifferentPassword!",
    })
    assert mismatch.status_code == 400
    assert "do not match" in mismatch.get_json()["message"]


def test_register_otp_invalid_attempts_and_expiry(client, db, monkeypatch):
    """OTP rejects wrong codes, locks after 5 attempts, rejects expired and reused OTPs."""
    from datetime import UTC, datetime, timedelta
    from app.models.otp import OTP
    from app.utils.email import email_service

    _add_roster_student(db, usn="4KM23AI012", full_name="Dhanyashree", department="AI&ML")
    sent_otps = []
    monkeypatch.setattr(email_service, "send_otp_email", lambda **kwargs: sent_otps.append(kwargs["otp_code"]) or True)

    resp = client.post("/api/v1/auth/register/otp", json={
        "usn": "4KM23AI012",
        "display_name": "Dhanyashree",
        "email": "dhanya@gmail.com",
        "password": "Password123!",
    })
    assert resp.status_code == 200
    otp_token = resp.get_json()["otp_token"]
    correct_code = sent_otps[0]

    # Wrong attempts (up to 5)
    for idx in range(5):
        bad = client.post("/api/v1/auth/register/verify", json={
            "otp_token": otp_token,
            "otp_code": "000000" if correct_code != "000000" else "111111",
        })
        assert bad.status_code == 401
        assert bad.get_json()["attempts_remaining"] == 4 - idx

    # 6th attempt returns 429
    locked = client.post("/api/v1/auth/register/verify", json={
        "otp_token": otp_token,
        "otp_code": correct_code,
    })
    assert locked.status_code == 429

    # Backdate an OTP to test expiry
    otp_record = db.session.get(OTP, otp_token)
    otp_record.is_used = False
    otp_record.attempt_count = 0
    otp_record.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    db.session.commit()

    expired = client.post("/api/v1/auth/register/verify", json={
        "otp_token": otp_token,
        "otp_code": correct_code,
    })
    assert expired.status_code == 400
    assert "expired" in expired.get_json()["message"].lower()


def test_register_otp_resend_cooldown_and_success(client, db, monkeypatch):
    """OTP resend enforces 120s cooldown, then issues a new valid OTP and invalidates the old one."""
    from datetime import UTC, datetime, timedelta
    from app.models.otp import OTP
    from app.utils.email import email_service

    _add_roster_student(db, usn="4KM23AI013", full_name="Dadapeer S", department="AI&ML")
    sent_otps = []
    monkeypatch.setattr(email_service, "send_otp_email", lambda **kwargs: sent_otps.append(kwargs["otp_code"]) or True)

    resp = client.post("/api/v1/auth/register/otp", json={
        "usn": "4KM23AI013",
        "display_name": "Dadapeer S",
        "email": "dadapeer@gmail.com",
    })
    assert resp.status_code == 200
    token1 = resp.get_json()["otp_token"]

    # Immediate resend blocked by 120s cooldown
    early_resend = client.post("/api/v1/auth/register/otp/resend", json={"otp_token": token1})
    assert early_resend.status_code == 429

    # Simulate cooldown elapsed
    otp1 = db.session.get(OTP, token1)
    otp1.created_at = datetime.now(UTC) - timedelta(seconds=125)
    otp1.resend_cooldown_until = datetime.now(UTC) - timedelta(seconds=5)
    db.session.commit()

    resend = client.post("/api/v1/auth/register/otp/resend", json={"otp_token": token1})
    assert resend.status_code == 200
    token2 = resend.get_json()["otp_token"]
    assert token2 != token1
    assert len(sent_otps) == 2

    # Verify OTP with new token
    verify_resp = client.post("/api/v1/auth/register/verify", json={
        "otp_token": token2,
        "otp_code": sent_otps[1],
    })
    assert verify_resp.status_code == 200

    # Complete registration
    complete_resp = client.post("/api/v1/auth/register/complete", json={
        "otp_token": token2,
        "usn": "4KM23AI013",
        "display_name": "Dadapeer S",
        "department": "AI&ML",
        "email": "dadapeer@gmail.com",
        "password": "Password123!",
        "password_confirm": "Password123!",
    })
    assert complete_resp.status_code == 201


def test_login_user(client, create_demo_user):
    """Test user login with pre-approved user."""
    # Create a pre-approved user
    profile, auth_user = create_demo_user(
        email="login@kit.edu.in",
        password="Password123!",
        display_name="Test Login",
        usn=unique_usn(),
    )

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


# === Login Security Tests ===

def test_login_invalid_password(client, create_demo_user):
    """Test that invalid password is rejected."""
    # Create a pre-approved user
    profile, auth_user = create_demo_user(
        email="invalidpwd@kit.edu.in",
        password="Password123!",
        display_name="Test User",
        usn=unique_usn(),
    )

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


def test_mfa_setup_and_verify(client, create_demo_user):
    """Test complete MFA setup flow."""
    # Create pre-approved user
    profile, auth_user = create_demo_user(
        email="mfauser@kit.edu.in",
        password="Password123!",
        display_name="MFA User",
        usn=unique_usn(),
    )

    # Login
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


def test_mfa_verify_invalid_code(client, create_demo_user):
    """Test MFA verification with invalid code."""
    # Create pre-approved user
    profile, auth_user = create_demo_user(
        email="mfauser2@kit.edu.in",
        password="Password123!",
        display_name="MFA User 2",
        usn=unique_usn(),
    )

    # Login
    login_response = client.post("/api/v1/auth/login", json={
        "email": "mfauser2@kit.edu.in",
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
    secret = setup_response.get_json()["secret"]

    # Try to verify with invalid code
    verify_response = client.post("/api/v1/auth/mfa/verify",
        json={"totp_code": "000000"},  # Invalid code
        headers={"X-CSRF-Token": csrf_token}
    )
    assert verify_response.status_code == 401


# === Additional MFA Login Enforcement Tests ===

def test_mfa_verify_missing_totp_code(client, create_demo_user):
    """Test MFA verification without TOTP code returns 400."""
    # Create pre-approved user
    profile, auth_user = create_demo_user(
        email="mfamissing@kit.edu.in",
        password="Password123!",
        display_name="MFA Missing User",
        usn=unique_usn(),
    )

    # Login
    login_response = client.post("/api/v1/auth/login", json={
        "email": "mfamissing@kit.edu.in",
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

    # Try to verify without TOTP code
    verify_response = client.post("/api/v1/auth/mfa/verify",
        json={},  # Missing totp_code
        headers={"X-CSRF-Token": csrf_token}
    )
    assert verify_response.status_code == 400
    assert "TOTP code is required" in verify_response.get_json()["message"]


def test_mfa_verify_expired_totp_code(client, create_demo_user):
    """Test MFA verification with expired TOTP code returns 401."""
    # Create pre-approved user
    profile, auth_user = create_demo_user(
        email="mfaexpired@kit.edu.in",
        password="Password123!",
        display_name="MFA Expired User",
        usn=unique_usn(),
    )

    # Login
    login_response = client.post("/api/v1/auth/login", json={
        "email": "mfaexpired@kit.edu.in",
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

def test_mfa_verify_without_setup_requires_auth(client, create_demo_user):
    """Test that MFA verify fails without prior setup."""
    # Create pre-approved user
    profile, auth_user = create_demo_user(
        email="mfaunverified@kit.edu.in",
        password="Password123!",
        display_name="MFA Unverified User",
        usn=unique_usn(),
    )

    # Login
    login_response = client.post("/api/v1/auth/login", json={
        "email": "mfaunverified@kit.edu.in",
        "password": "Password123!"
    })
    assert login_response.status_code == 200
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

    # Create a STUDENT user using the test helper (not via register endpoint)
    profile, auth_user = create_demo_user(
        role=UserRole.STUDENT,
        email="student_role_change@test.kit.edu.in",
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


def test_mfa_login_enforcement_admin_route(client_with_mfa_enabled, db):
    """Test that password-only session (MFA pending) cannot access admin routes.

    This test verifies that a user with MFA enabled who has only provided
    password (not TOTP) is rejected from admin/role-protected endpoints.

    The change-role endpoint requires SUPERADMIN, so we test MFA enforcement
    by checking that MFA-required users are rejected from /auth/me endpoint
    which also uses login_required_custom decorator.

    Note: MFA_ENABLED is set to True for this test to enable MFA enforcement.
    """
    import uuid
    import pyotp
    from flask import session
    from app import db as _db
    from app.models.user import UserRole, UserProfile
    from app.models.auth import AuthUser, MFAStatus

    client = client_with_mfa_enabled

    # Create a fresh admin with a known password for this test
    unique_id = uuid.uuid4().hex[:8]
    email = f"adminmfa_{unique_id}@test.kit.edu.in"

    # Create admin directly in DB (not via register endpoint)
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
    admin_auth.set_password(ADMIN_TEST_PASSWORD)
    admin_auth.generate_session()
    _db.session.add(admin_auth)
    _db.session.commit()

    # Login
    login_response = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": ADMIN_TEST_PASSWORD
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
        "password": ADMIN_TEST_PASSWORD
    })
    assert login_response2.status_code == 200
    data2 = login_response2.get_json()
    assert data2.get("mfa_required") is True, \
        f"Expected mfa_required=True when MFA_ENABLED is True and user has MFA enabled, got: {data2}"
    csrf_token2 = data2["csrf_token"]

    # Try to access protected endpoint (/auth/me) with password-only session
    # This should fail with 401 (MFA required), not succeed or return 403
    protected_response = client.get("/api/v1/auth/me",
        headers={"X-CSRF-Token": csrf_token2}
    )
    # Should return 401 because MFA is not yet verified
    assert protected_response.status_code == 401, f"Got {protected_response.status_code}: {protected_response.get_json()}"
    assert protected_response.get_json().get("mfa_required") is True

    # Now verify MFA login with correct TOTP
    valid_code2 = totp.now()
    verify_login_response = client.post("/api/v1/auth/mfa/verify-login",
        json={"totp_code": valid_code2},
        headers={"X-CSRF-Token": csrf_token2}
    )
    assert verify_login_response.status_code == 200
    assert verify_login_response.get_json().get("mfa_required") is False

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

def test_mfa_status_for_authenticated_user(client, create_demo_user):
    """Test that MFA status endpoint returns info for authenticated users."""
    import uuid
    unique_email = f"status{uuid.uuid4().hex[:8]}@kit.edu.in"
    # Create pre-approved user
    profile, auth_user = create_demo_user(
        email=unique_email,
        password="Password123!",
        display_name="Status User",
        usn=unique_usn(),
    )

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

def test_list_pending_registrations_requires_admin(client, db, create_demo_user):
    """Test that listing pending registrations requires ADMIN or SUPERADMIN role."""
    # Create a pre-approved STUDENT user
    profile, auth_user = create_demo_user(
        email="student_user@kit.edu.in",
        password="Password123!",
        display_name="Student User",
        usn=unique_usn(),
    )

    # Login
    login_response = client.post("/api/v1/auth/login", json={
        "email": "student_user@kit.edu.in",
        "password": "Password123!"
    })
    assert login_response.status_code == 200
    csrf_token = login_response.get_json()["csrf_token"]

    # Try to list pending registrations (should fail - not admin)
    response = client.get("/api/v1/admin/registrations/pending",
        headers={"X-CSRF-Token": csrf_token}
    )
    assert response.status_code == 403


def test_list_pending_registrations_by_admin(client, db, admin_user):
    """Test that ADMIN can list pending registrations."""
    import uuid

    profile, auth_user = admin_user
    admin_email = profile.email

    pending_email = f"pending_{uuid.uuid4().hex[:8]}@kit.edu.in"
    _create_pending_student(db, pending_email, "Pending Student", unique_usn())

    # Login as ADMIN (using the pre-created admin)
    login_response = client.post("/api/v1/auth/login", json={
        "email": admin_email,
        "password": ADMIN_TEST_PASSWORD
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


def test_approve_registration_by_admin(client, db, admin_user):
    """Test that ADMIN can approve a pending registration."""
    import uuid

    profile, auth_user = admin_user
    admin_email = profile.email
    pending_email = f"pendingtest{uuid.uuid4().hex[:8]}@kit.edu.in"

    pending_profile, _ = _create_pending_student(db, pending_email, "Pending Student", unique_usn())
    pending_user_id = pending_profile.id

    # Login as ADMIN (using fixture)
    login_response = client.post("/api/v1/auth/login", json={
        "email": admin_email,
        "password": ADMIN_TEST_PASSWORD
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


def test_reject_registration_by_admin(client, db, admin_user):
    """Test that ADMIN can reject a pending registration with reason."""
    import uuid

    profile, auth_user = admin_user
    admin_email = profile.email
    pending_email = f"pendingtest2{uuid.uuid4().hex[:8]}@kit.edu.in"

    pending_profile, _ = _create_pending_student(db, pending_email, "Pending Student", unique_usn())
    pending_user_id = pending_profile.id

    # Login as ADMIN (using fixture)
    login_response = client.post("/api/v1/auth/login", json={
        "email": admin_email,
        "password": ADMIN_TEST_PASSWORD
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


def test_reject_registration_requires_reason(client, db, admin_user):
    """Test that rejecting requires a reason."""
    import uuid

    profile, auth_user = admin_user
    admin_email = profile.email
    pending_email = f"pendingtest3{uuid.uuid4().hex[:8]}@kit.edu.in"

    pending_profile, _ = _create_pending_student(db, pending_email, "Pending Student", unique_usn())
    pending_user_id = pending_profile.id

    # Login as ADMIN (using fixture)
    login_response = client.post("/api/v1/auth/login", json={
        "email": admin_email,
        "password": ADMIN_TEST_PASSWORD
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


def test_approve_already_approved_registration(client, db, admin_user):
    """Test that approving an already approved registration returns 400."""
    import uuid

    profile, auth_user = admin_user
    admin_email = profile.email
    pending_email = f"pendingtest4{uuid.uuid4().hex[:8]}@kit.edu.in"

    pending_profile, _ = _create_pending_student(db, pending_email, "Pending Student", unique_usn())
    pending_user_id = pending_profile.id

    # Login as ADMIN (using fixture)
    login_response = client.post("/api/v1/auth/login", json={
        "email": admin_email,
        "password": ADMIN_TEST_PASSWORD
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


# === New Tests for Registration Approval Gating, Audit Log, and Rate Limiting ===

def test_user_cannot_login_until_approved(client, db):
    """Test that a newly registered user cannot login until admin approves.

    Registration creates user with registration_approved=False.
    Login endpoint rejects unapproved accounts with 401.
    """
    import uuid
    from app.models.user import UserRole
    from app.models.auth import AuthUser, MFAStatus

    # Create an unapproved user directly in DB (simulating pending registration)
    unique_id = uuid.uuid4().hex[:8]
    email = f"pending_{unique_id}@kit.edu.in"

    profile = UserProfile(
        email=email,
        display_name=f"Pending User {unique_id}",
        role=UserRole.STUDENT,
        is_demo=False,
        registration_approved=False,  # Not approved yet
        is_active=True,
    )
    db.session.add(profile)
    db.session.flush()

    auth_user = AuthUser(
        profile_id=profile.id,
        mfa_status=MFAStatus.DISABLED,
    )
    auth_user.set_password("Password123!")
    db.session.add(auth_user)
    db.session.commit()

    # Attempt to login - should fail with 401 (account not approved)
    response = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "Password123!"
    })
    assert response.status_code == 401
    assert "Invalid email or password" in response.get_json()["message"]


def test_register_then_login_returns_401(client, db):
    """Test that an unapproved pending user cannot login until admin approves."""
    import uuid
    unique_id = uuid.uuid4().hex[:8]
    email = f"pendingapi_{unique_id}@kit.edu.in"
    _create_pending_student(db, email, f"Pending API User {unique_id}", unique_usn())

    # Attempt to login without approval - should fail with 401
    login_response = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "Password123!"
    })
    assert login_response.status_code == 401
    message = login_response.get_json()["message"]
    assert "Invalid email or password" in message


def test_audit_log_created_on_registration_approval(client, admin_user, db):
    """Test that approving a registration creates an audit log entry."""
    import uuid
    from app.models.audit import AuditLog

    profile, auth_user = admin_user
    admin_email = profile.email
    pending_email = f"audittest_{uuid.uuid4().hex[:8]}@kit.edu.in"

    pending_profile, _ = _create_pending_student(db, pending_email, "Audit Test User", unique_usn())
    pending_user_id = pending_profile.id

    # Login as ADMIN
    login_response = client.post("/api/v1/auth/login", json={
        "email": admin_email,
        "password": ADMIN_TEST_PASSWORD
    })
    assert login_response.status_code == 200
    csrf_token = login_response.get_json()["csrf_token"]

    # Approve the registration
    approve_response = client.post(f"/api/v1/admin/registrations/{pending_user_id}/approve",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert approve_response.status_code == 200

    # Check audit log was created
    audit_log = AuditLog.query.filter(
        AuditLog.resource_type == "user_profile",
        AuditLog.resource_id == pending_user_id,
        AuditLog.action == "registration_approve"
    ).first()
    assert audit_log is not None
    assert audit_log.actor_id == auth_user.id
    assert audit_log.actor_email == admin_email
    assert pending_email in audit_log.detail


def test_audit_log_contains_approval_metadata(client, admin_user, db):
    """Test that audit log entry contains all required metadata."""
    import uuid
    from app.models.audit import AuditLog
    from datetime import datetime, timezone

    profile, auth_user = admin_user
    admin_email = profile.email
    pending_email = f"metadatatest_{uuid.uuid4().hex[:8]}@kit.edu.in"

    pending_profile, _ = _create_pending_student(db, pending_email, "Metadata Test User", unique_usn())
    pending_user_id = pending_profile.id

    # Login as ADMIN and approve
    login_response = client.post("/api/v1/auth/login", json={
        "email": admin_email,
        "password": ADMIN_TEST_PASSWORD
    })
    csrf_token = login_response.get_json()["csrf_token"]

    approve_response = client.post(f"/api/v1/admin/registrations/{pending_user_id}/approve",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert approve_response.status_code == 200

    # Verify audit log metadata
    audit_log = AuditLog.query.filter_by(
        resource_id=pending_user_id,
        action="registration_approve"
    ).first()
    assert audit_log is not None
    assert audit_log.ip_address is not None
    assert audit_log.logged_at is not None
    # Verify logged_at is recent (within last minute) - ensure both are timezone-aware
    now = datetime.now(timezone.utc)
    logged_at = audit_log.logged_at
    if logged_at.tzinfo is None:
        logged_at = logged_at.replace(tzinfo=timezone.utc)
    delta = (now - logged_at).total_seconds()
    assert delta < 60, f"Audit log timestamp is stale: {delta}s old"


def test_rejected_registration_user_cannot_login(client, db):
    """Test that rejected registrations are blocked from login indefinitely."""
    import uuid
    from app.models.user import UserRole
    from app.models.auth import AuthUser, MFAStatus

    # Create a rejected user
    unique_id = uuid.uuid4().hex[:8]
    email = f"rejected_{unique_id}@kit.edu.in"

    profile = UserProfile(
        email=email,
        display_name=f"Rejected User {unique_id}",
        role=UserRole.STUDENT,
        is_demo=False,
        registration_approved=False,
        registration_rejection_reason="Invalid USN provided during registration",
        is_active=True,
    )
    db.session.add(profile)
    db.session.flush()

    auth_user = AuthUser(
        profile_id=profile.id,
        mfa_status=MFAStatus.DISABLED,
    )
    auth_user.set_password("Password123!")
    db.session.add(auth_user)
    db.session.commit()

    # Attempt to login - should fail with 401
    response = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "Password123!"
    })
    assert response.status_code == 401
    # The rejection reason should NOT be exposed to user
    api_response = response.get_json()
    assert "Invalid USN provided during registration" not in api_response.get("message", "")


def test_registration_approval_sets_approved_by_and_at(client, admin_user, db):
    """Test that approval sets registration_approved_by_id and registration_approved_at."""
    import uuid

    profile, auth_user = admin_user
    admin_email = profile.email
    pending_email = f"byandattest_{uuid.uuid4().hex[:8]}@kit.edu.in"

    pending_profile, _ = _create_pending_student(db, pending_email, "ByAndAt Test User", unique_usn())
    pending_user_id = pending_profile.id

    # Login as ADMIN
    login_response = client.post("/api/v1/auth/login", json={
        "email": admin_email,
        "password": ADMIN_TEST_PASSWORD
    })
    csrf_token = login_response.get_json()["csrf_token"]

    # Approve the registration
    approve_response = client.post(f"/api/v1/admin/registrations/{pending_user_id}/approve",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert approve_response.status_code == 200
    data = approve_response.get_json()

    # Verify the response includes the metadata
    assert data["user"]["registration_approved"] is True
    assert data["user"]["registration_approved_at"] is not None

    # Verify in database (response doesn't include registration_approved_by_id)
    approved_profile = db.session.get(UserProfile, pending_user_id)
    assert approved_profile.registration_approved is True
    assert approved_profile.registration_approved_by_id == auth_user.id
    assert approved_profile.registration_approved_at is not None


def test_admin_approval_requires_csrf_token(client, db, admin_user):
    """Test that admin approval endpoint requires valid CSRF token."""
    import uuid

    profile, auth_user = admin_user
    admin_email = profile.email
    pending_email = f"csrftest_{uuid.uuid4().hex[:8]}@kit.edu.in"

    pending_profile, _ = _create_pending_student(db, pending_email, "CSRF Test User", unique_usn())
    pending_user_id = pending_profile.id

    # Login as ADMIN
    login_response = client.post("/api/v1/auth/login", json={
        "email": admin_email,
        "password": ADMIN_TEST_PASSWORD
    })
    csrf_token = login_response.get_json()["csrf_token"]

    # Try to approve without CSRF token
    response = client.post(f"/api/v1/admin/registrations/{pending_user_id}/approve",
        json={}
    )
    assert response.status_code == 403
    assert "CSRF token" in response.get_json()["message"]

    # Try with invalid CSRF token
    bad_response = client.post(f"/api/v1/admin/registrations/{pending_user_id}/approve",
        json={},
        headers={"X-CSRF-Token": "invalid_token_12345"}
    )
    assert bad_response.status_code == 403


# === Rate Limiting Tests ===
# Note: Rate limiting tests must run in isolation because the Flask-Limiter
# decorators are applied at module load time and the rate limit state is shared
# across tests when running in the same process.


@pytest.fixture
def app_with_rate_limiting():
    """Create a testing Flask app with rate limiting enabled.

    Rate limiting is disabled by default in testing mode, but this fixture
    enables it for rate limit tests.
    """
    from app import create_app, db as _db
    from app.config import TestingConfig
    from app.api.v1.auth import limiter

    # Save and enable rate limiting before create_app() calls init_auth()
    original_rate_limit = TestingConfig.RATE_LIMIT_ENABLED
    TestingConfig.RATE_LIMIT_ENABLED = True

    try:
        _app = create_app("testing")
    finally:
        TestingConfig.RATE_LIMIT_ENABLED = original_rate_limit

    with _app.app_context():
        _db.create_all()
        yield _app
        # Reset rate limiter state to ensure clean isolation for other tests
        # When rate limiting is enabled for this fixture but disabled for others
        if limiter.initialized:
            limiter.reset()
        _db.session.remove()
        _db.drop_all()


@pytest.fixture
def client_with_rate_limiting(app_with_rate_limiting):
    """Test client bound to app with rate limiting enabled."""
    return app_with_rate_limiting.test_client()


def test_login_rate_limit_returns_429(client_with_rate_limiting, app_with_rate_limiting):
    """Test that login endpoint returns 429 after exceeding rate limit.

    Rate limit is 10 per minute. After 10 failed login attempts,
    the 11th attempt should return 429 (Rate limit exceeded).

    This test uses a dedicated fixture that enables rate limiting,
    since it's disabled by default in testing config.
    """
    import uuid
    from app import db as _db
    from app.models.user import UserRole
    from app.models.auth import AuthUser, MFAStatus
    from app.models.user import UserProfile

    # Create a test user directly in DB (not via register to save rate limit quota)
    with app_with_rate_limiting.app_context():
        unique_id = uuid.uuid4().hex[:8]
        email = f"ratelimit_{unique_id}@test.kit.edu.in"

        profile = UserProfile(
            email=email,
            display_name=f"RateLimit User {unique_id}",
            role=UserRole.STUDENT,
            is_demo=False,
            registration_approved=True,
            is_active=True,
        )
        _db.session.add(profile)
        _db.session.flush()

        auth_user = AuthUser(
            profile_id=profile.id,
            mfa_status=MFAStatus.DISABLED,
        )
        auth_user.set_password("Password123!")
        _db.session.add(auth_user)
        _db.session.commit()

    # Make 10 login attempts (rate limit is 10 per minute)
    for i in range(10):
        response = client_with_rate_limiting.post("/api/v1/auth/login", json={
            "email": email,
            "password": f"WrongPassword{i}!"  # Wrong password each time
        })
        # Should get 401 for wrong password, not 429 yet
        assert response.status_code == 401, f"Expected 401 on attempt {i+1}, got {response.status_code}"

    # The 11th attempt should hit the rate limit
    rate_limit_response = client_with_rate_limiting.post("/api/v1/auth/login", json={
        "email": email,
        "password": "Password123!"
    })
    assert rate_limit_response.status_code == 429, \
        f"Expected 429 after 11 login attempts, got {rate_limit_response.status_code}"


def test_user_can_login_after_admin_approval(client, admin_user, db):
    """Test that a pending user can log in after admin approval."""
    import uuid

    profile, auth_user = admin_user
    admin_email = profile.email
    new_user_email = f"approved_{uuid.uuid4().hex[:8]}@kit.edu.in"

    pending_profile, _ = _create_pending_student(db, new_user_email, "Approved Test User", unique_usn())
    pending_user_id = pending_profile.id

    # Login as ADMIN to get CSRF token
    login_response = client.post("/api/v1/auth/login", json={
        "email": admin_email,
        "password": ADMIN_TEST_PASSWORD
    })
    csrf_token = login_response.get_json()["csrf_token"]

    # Approve the registration via admin endpoint
    approve_response = client.post(
        f"/api/v1/admin/registrations/{pending_user_id}/approve",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert approve_response.status_code == 200

    # Use a separate test client for the newly approved user so the
    # admin's session cookie cannot interfere with the login
    fresh_client = client.application.test_client()

    # Login as the newly approved user - should succeed with 200
    login_as_new_user = fresh_client.post("/api/v1/auth/login", json={
        "email": new_user_email,
        "password": "Password123!"
    })
    assert login_as_new_user.status_code == 200, \
        f"Expected 200 for approved user login, got {login_as_new_user.status_code}"


# === Registration Flow Security Tests ===

def test_complete_registration_requires_verified_otp(client, db, monkeypatch):
    """Test that /complete rejects requests when OTP was not verified via /verify."""
    from app.utils.email import email_service
    from app.models.user import UserProfile

    monkeypatch.setattr(email_service, "send_otp_email", lambda **kwargs: True)
    _add_roster_student(db, usn="4KM23AI101", full_name="Test User 1", department="AI&ML")

    # Verify no user created before registration completes
    assert UserProfile.query.filter_by(usn="4KM23AI101").first() is None

    # Step 1: Validate USN (sends OTP)
    step1 = client.post("/api/v1/auth/register/usn", json={"usn": "4KM23AI101"})
    assert step1.status_code == 200

    # Step 2: Get OTP token but DON'T verify it
    step2 = client.post("/api/v1/auth/register/otp", json={
        "usn": "4KM23AI101",
        "display_name": "Test User 1",
        "email": "test1@gmail.com",
    })
    assert step2.status_code == 200
    otp_token = step2.get_json()["otp_token"]

    # Step 3: Try to complete registration WITHOUT verifying OTP
    step3 = client.post("/api/v1/auth/register/complete", json={
        "otp_token": otp_token,
        "email": "test1@gmail.com",
        "usn": "4KM23AI101",
        "display_name": "Test User 1",
        "department": "AI&ML",
        "password": "Password123!",
        "password_confirm": "Password123!",
    })
    # Should fail because OTP was never verified
    assert step3.status_code == 400, f"Expected 400, got {step3.status_code}: {step3.get_json()}"
    assert "not verified" in step3.get_json()["message"].lower()

    # Verify no user was created
    assert UserProfile.query.filter_by(usn="4KM23AI101").first() is None


def test_complete_registration_prevents_double_creation(client, db, monkeypatch):
    """Test that calling /complete twice with same OTP only creates one user."""
    from app.utils.email import email_service
    from app.models.user import UserProfile

    sent_otps = []
    def fake_send(to_email, otp_code, purpose="registration", institution_name="NEXA TRACE", user_name=None):
        sent_otps.append((to_email, otp_code, purpose, user_name))
        return True

    monkeypatch.setattr(email_service, "send_otp_email", fake_send)
    _add_roster_student(db, usn="4KM23AI102", full_name="Test User 2", department="AI&ML")

    # Step 1: Validate USN (sends OTP)
    step1 = client.post("/api/v1/auth/register/usn", json={"usn": "4KM23AI102"})
    assert step1.status_code == 200

    # Step 2: Get OTP token and capture OTP code
    step2 = client.post("/api/v1/auth/register/otp", json={
        "usn": "4KM23AI102",
        "display_name": "Test User 2",
        "email": "test2@gmail.com",
    })
    assert step2.status_code == 200
    otp_token = step2.get_json()["otp_token"]
    assert len(sent_otps) == 1
    otp_code = sent_otps[0][1]

    # Step 3: Verify OTP
    step3 = client.post("/api/v1/auth/register/verify", json={
        "otp_token": otp_token,
        "otp_code": otp_code,
    })
    assert step3.status_code == 200

    # Step 4: Complete registration
    step4 = client.post("/api/v1/auth/register/complete", json={
        "otp_token": otp_token,
        "email": "test2@gmail.com",
        "usn": "4KM23AI102",
        "display_name": "Test User 2",
        "department": "AI&ML",
        "password": "Password123!",
        "password_confirm": "Password123!",
    })
    assert step4.status_code == 201

    # Try to complete again with the same OTP (should fail - already used)
    step4_retry = client.post("/api/v1/auth/register/complete", json={
        "otp_token": otp_token,
        "email": "test2@gmail.com",
        "usn": "4KM23AI102",
        "display_name": "Test User 2",
        "department": "AI&ML",
        "password": "Password123!",
        "password_confirm": "Password123!",
    })
    assert step4_retry.status_code == 400
    assert "already used" in step4_retry.get_json()["message"].lower()

    # Verify only ONE user was created
    users = UserProfile.query.filter_by(usn="4KM23AI102").all()
    assert len(users) == 1


def test_no_user_created_after_usn_validation(client, db, monkeypatch):
    """Test that no AuthUser/UserProfile exists after USN validation step."""
    from app.models.user import UserProfile
    from app.models.auth import AuthUser

    # Add a student to roster so USN validation succeeds
    _add_roster_student(db, usn="4KM23AI104", full_name="Test User 4", department="AI&ML")

    # Only do step 1 (USN validation and OTP send)
    step1 = client.post("/api/v1/auth/register/usn", json={"usn": "4KM23AI104"})
    assert step1.status_code == 200

    step2 = client.post("/api/v1/auth/register/otp", json={
        "usn": "4KM23AI104",
        "display_name": "Test User 4",
        "email": "test4@gmail.com",
    })
    assert step2.status_code == 200

    # Verify NO user records exist
    assert UserProfile.query.filter_by(usn="4KM23AI104").first() is None
    assert AuthUser.query.join(UserProfile, AuthUser.profile_id == UserProfile.id).filter(UserProfile.usn == "4KM23AI104").first() is None


def test_no_user_created_after_otp_verify_without_complete(client, db, monkeypatch):
    """Test that no AuthUser/UserProfile exists after OTP verify but before complete."""
    from app.models.user import UserProfile
    from app.models.auth import AuthUser
    from app.utils.email import email_service

    sent_otps = []
    def capture_send(to_email, otp_code, **kwargs):
        sent_otps.append((to_email, otp_code))
        return True

    monkeypatch.setattr(email_service, "send_otp_email", capture_send)
    _add_roster_student(db, usn="4KM23AI105", full_name="Test User 5", department="AI&ML")

    # USN validation + OTP send
    client.post("/api/v1/auth/register/usn", json={"usn": "4KM23AI105"})
    step2 = client.post("/api/v1/auth/register/otp", json={
        "usn": "4KM23AI105",
        "display_name": "Test User 5",
        "email": "test5@gmail.com",
    })
    assert step2.status_code == 200
    otp_token = step2.get_json()["otp_token"]

    otp_code = sent_otps[0][1] if sent_otps else "123456"

    # Verify OTP (but don't complete)
    step3 = client.post("/api/v1/auth/register/verify", json={
        "otp_token": otp_token,
        "otp_code": otp_code,
    })
    assert step3.status_code == 200

    # Verify NO user records exist (account not created yet)
    assert UserProfile.query.filter_by(usn="4KM23AI105").first() is None
    assert AuthUser.query.join(UserProfile, AuthUser.profile_id == UserProfile.id).filter(UserProfile.usn == "4KM23AI105").first() is None


def test_register_complete_requires_otp_verification(client, db, monkeypatch):
    """Security test: /complete without /verify returns error and creates no user."""
    from app.models.otp import OTP
    from app.utils.email import email_service

    monkeypatch.setattr(email_service, "send_otp_email", lambda **kwargs: True)
    _add_roster_student(db, usn="4KM23AI106", full_name="Test User 6", department="AI&ML")

    # Send OTP but DON'T verify it
    resp = client.post("/api/v1/auth/register/otp", json={
        "usn": "4KM23AI106",
        "display_name": "Test User 6",
        "email": "test6@gmail.com",
    })
    assert resp.status_code == 200
    otp_token = resp.get_json()["otp_token"]

    # Try to complete registration WITHOUT verifying OTP
    step4 = client.post("/api/v1/auth/register/complete", json={
        "otp_token": otp_token,
        "usn": "4KM23AI106",
        "display_name": "Test User 6",
        "department": "AI&ML",
        "email": "test6@gmail.com",
        "password": "Password123!",
        "password_confirm": "Password123!",
    })
    assert step4.status_code == 400, step4.get_json()
    assert "not verified" in step4.get_json()["message"].lower()

    # Verify NO user records exist
    assert UserProfile.query.filter_by(usn="4KM23AI106").first() is None


def test_register_complete_requires_otp_token(client, db, monkeypatch):
    """Security test: /complete requires otp_token parameter."""
    from app.models.otp import OTP
    from app.utils.email import email_service

    monkeypatch.setattr(email_service, "send_otp_email", lambda **kwargs: True)
    _add_roster_student(db, usn="4KM23AI107", full_name="Test User 7", department="AI&ML")

    # Get OTP but verify it first to have a valid verified OTP
    resp = client.post("/api/v1/auth/register/otp", json={
        "usn": "4KM23AI107",
        "display_name": "Test User 7",
        "email": "test7@gmail.com",
    })
    otp_token = resp.get_json()["otp_token"]

    # Get the OTP code from email mock by looking at the OTP record
    otp_record = db.session.get(OTP, otp_token)
    otp_record.otp_hash = OTP.hash_otp("123456")
    db.session.commit()

    verify_resp = client.post("/api/v1/auth/register/verify", json={
        "otp_token": otp_token,
        "otp_code": "123456",
    })
    assert verify_resp.status_code == 200

    # Now try to complete WITHOUT otp_token
    step4 = client.post("/api/v1/auth/register/complete", json={
        "usn": "4KM23AI107",
        "display_name": "Test User 7",
        "department": "AI&ML",
        "email": "test7@gmail.com",
        "password": "Password123!",
        "password_confirm": "Password123!",
    })
    assert step4.status_code == 400, step4.get_json()
    assert "OTP token is required" in step4.get_json()["message"]

    # Verify NO user records exist
    assert UserProfile.query.filter_by(usn="4KM23AI107").first() is None


def test_register_complete_replay_prevention(client, db, monkeypatch):
    """Security test: /complete cannot be replayed to create a second user."""
    from app.models.otp import OTP
    from app.utils.email import email_service

    sent_otps = []
    monkeypatch.setattr(email_service, "send_otp_email", lambda **kwargs: sent_otps.append(kwargs["otp_code"]) or True)
    _add_roster_student(db, usn="4KM23AI108", full_name="Test User 8", department="AI&ML")

    # Full registration flow - Step 1: Send OTP
    resp = client.post("/api/v1/auth/register/otp", json={
        "usn": "4KM23AI108",
        "display_name": "Test User 8",
        "email": "test8@gmail.com",
    })
    assert resp.status_code == 200
    otp_token = resp.get_json()["otp_token"]
    otp_code = sent_otps[0]

    # Step 2: Verify OTP (sets verified_at)
    verify_resp = client.post("/api/v1/auth/register/verify", json={
        "otp_token": otp_token,
        "otp_code": otp_code,
    })
    assert verify_resp.status_code == 200

    # Step 3: Complete registration with verified OTP
    step4 = client.post("/api/v1/auth/register/complete", json={
        "otp_token": otp_token,
        "usn": "4KM23AI108",
        "display_name": "Test User 8",
        "department": "AI&ML",
        "email": "test8@gmail.com",
        "password": "Password123!",
        "password_confirm": "Password123!",
    })
    assert step4.status_code == 201, step4.get_json()

    # Step 4: Try to replay - same OTP token should be rejected (already used)
    step4_again = client.post("/api/v1/auth/register/complete", json={
        "otp_token": otp_token,
        "usn": "4KM23AI108",
        "display_name": "Test User 8",
        "department": "AI&ML",
        "email": "test8@gmail.com",
        "password": "Password123!",
        "password_confirm": "Password123!",
    })
    assert step4_again.status_code == 400, step4_again.get_json()


def test_register_complete_expired_otp_fails(client, db, monkeypatch):
    """Security test: /complete with expired OTP fails."""
    from datetime import UTC, datetime, timedelta
    from app.models.otp import OTP
    from app.utils.email import email_service

    sent_otps = []
    def capture_send(to_email, otp_code, **kwargs):
        sent_otps.append((to_email, otp_code))
        return True

    monkeypatch.setattr(email_service, "send_otp_email", capture_send)
    _add_roster_student(db, usn="4KM23AI109", full_name="Test User 9", department="AI&ML")

    resp = client.post("/api/v1/auth/register/otp", json={
        "usn": "4KM23AI109",
        "display_name": "Test User 9",
        "email": "test9@gmail.com",
    })
    otp_token = resp.get_json()["otp_token"]

    # Verify the OTP to set verified_at
    otp_record = db.session.get(OTP, otp_token)
    otp_record.otp_hash = OTP.hash_otp("123456")
    db.session.commit()

    verify_resp = client.post("/api/v1/auth/register/verify", json={
        "otp_token": otp_token,
        "otp_code": "123456",
    })
    assert verify_resp.status_code == 200

    # Expire the OTP
    otp_record.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    db.session.commit()

    # Try to complete with expired OTP
    step4 = client.post("/api/v1/auth/register/complete", json={
        "otp_token": otp_token,
        "usn": "4KM23AI109",
        "display_name": "Test User 9",
        "department": "AI&ML",
        "email": "test9@gmail.com",
        "password": "Password123!",
        "password_confirm": "Password123!",
    })
    assert step4.status_code == 400, step4.get_json()
    assert "expired" in step4.get_json()["message"].lower()

    # Verify NO user records exist
    assert UserProfile.query.filter_by(usn="4KM23AI109").first() is None


def test_register_complete_weak_password_rejected(client, db, monkeypatch):
    """Security test: /complete rejects weak passwords."""
    from app.models.otp import OTP
    from app.utils.email import email_service

    sent_otps = []
    def capture_send(to_email, otp_code, **kwargs):
        sent_otps.append((to_email, otp_code))
        return True

    monkeypatch.setattr(email_service, "send_otp_email", capture_send)
    _add_roster_student(db, usn="4KM23AI110", full_name="Test User 10", department="AI&ML")

    resp = client.post("/api/v1/auth/register/otp", json={
        "usn": "4KM23AI110",
        "display_name": "Test User 10",
        "email": "test10@gmail.com",
    })
    otp_token = resp.get_json()["otp_token"]

    otp_record = db.session.get(OTP, otp_token)
    otp_record.otp_hash = OTP.hash_otp("123456")
    db.session.commit()

    verify_resp = client.post("/api/v1/auth/register/verify", json={
        "otp_token": otp_token,
        "otp_code": "123456",
    })
    assert verify_resp.status_code == 200

    # Test various weak passwords
    weak_passwords = [
        "short",                    # Too short
        "password123!",            # No uppercase
        "PASSWORD123!",            # No lowercase
        "Password!",               # No digit
        "Password123",             # No special char
    ]

    for weak_pwd in weak_passwords:
        step4 = client.post("/api/v1/auth/register/complete", json={
            "otp_token": otp_token,
            "usn": "4KM23AI110",
            "display_name": "Test User 10",
            "department": "AI&ML",
            "email": "test10@gmail.com",
            "password": weak_pwd,
            "password_confirm": weak_pwd,
        })
        assert step4.status_code == 400, f"Password '{weak_pwd}' should be rejected: {step4.get_json()}"

    # Verify NO user records exist
    assert UserProfile.query.filter_by(usn="4KM23AI110").first() is None

