"""
tests/test_registration_no_roster.py
Tests for registration flow when roster validation is disabled.

Tests the full 3-step registration flow:
1. POST /auth/register/otp - Send OTP with USN, email, display_name (no roster check)
2. POST /auth/register/verify - Verify OTP
3. POST /auth/register/complete - Complete registration with password

When REQUIRE_ROSTER_CHECK=false, the StudentRoster table can be empty and
registration should still work. Department is optional.
"""

from app.models.student_roster import StudentRoster
from app.utils.email import email_service


def test_full_registration_flow_without_roster(client, db, monkeypatch):
    """
    Test the complete registration flow when REQUIRE_ROSTER_CHECK is false.

    This test uses an empty StudentRoster table and should successfully
    register a student without any roster validation.
    """
    from app.utils.email import email_service

    assert StudentRoster.query.count() == 0, "StudentRoster should be empty for this test"

    usn = "4KM23AI008"
    email = "test.student@example.com"
    display_name = "Test Student"

    # Capture OTP by monkeypatching email service
    sent_otps = []
    def fake_send_otp(to_email, otp_code, purpose="registration", institution_name="NEXA TRACE", user_name=None):
        sent_otps.append((to_email, otp_code, purpose, user_name))
        return True

    monkeypatch.setattr(email_service, "send_otp_email", fake_send_otp)

    # Step 1: Send OTP (should succeed without roster check)
    response = client.post("/api/v1/auth/register/otp", json={
        "usn": usn,
        "email": email,
        "display_name": display_name,
    })
    assert response.status_code == 200, f"OTP send failed: {response.get_json()}"
    data = response.get_json()
    assert data["message"] == "OTP sent to your email"
    assert data["email"] == email
    assert "otp_token" in data
    otp_token = data["otp_token"]
    assert data["expires_in"] == 300

    # Get the OTP code from email mock
    assert len(sent_otps) == 1, "OTP should have been captured"
    otp_code = sent_otps[0][1]

    # Step 2: Verify OTP with captured code
    response = client.post("/api/v1/auth/register/verify", json={
        "otp_token": otp_token,
        "otp_code": otp_code,
    })
    assert response.status_code == 200, f"OTP verify failed: {response.get_json()}"

    # Step 3: Complete registration with password
    password = "SecurePass123!"
    response = client.post("/api/v1/auth/register/complete", json={
        "otp_token": otp_token,
        "email": email,
        "usn": usn,
        "display_name": display_name,
        "password": password,
        "password_confirm": password,
    })
    assert response.status_code == 201, f"Complete registration failed: {response.get_json()}"
    data = response.get_json()
    assert data["message"] == "Registration successful! Your account is now active."
    assert data["user"]["email"] == email
    assert data["user"]["usn"] == usn
    assert data["user"]["display_name"] == display_name
    assert data["user"]["role"] == "STUDENT"
    assert data["user"]["is_active"]
    assert data["user"]["registration_approved"]

    # Verify user was created
    from app.models.user import UserProfile, UserRole
    user = UserProfile.query.filter_by(usn=usn).first()
    assert user is not None
    assert user.email == email
    assert user.role == UserRole.STUDENT
    assert user.is_active
    assert user.registration_approved


def test_registration_send_otp_status_200_empty_roster(client, db):
    """
    Verification test: POST /api/v1/auth/register/otp with USN 4KM23AI008
    and empty StudentRoster should return HTTP 200.
    """
    StudentRoster.query.delete()
    db.session.commit()

    usn = "4KM23AI008"
    response = client.post("/api/v1/auth/register/otp", json={
        "usn": usn,
        "email": "student@test.edu",
        "display_name": "Test User",
    })
    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.get_json()}"


def test_registration_with_department_when_roster_disabled(client, db, monkeypatch):
    """
    Test that department can be provided and stored when roster check is disabled.
    """

    usn = "4KM23AI009"
    email = "dept.test@test.edu"
    display_name = "Dept Test User"
    department = "CSE"

    sent_otps = []
    monkeypatch.setattr(email_service, "send_otp_email", lambda **kw: (sent_otps.append(kw) or True))

    response = client.post("/api/v1/auth/register/otp", json={
        "usn": usn,
        "email": email,
        "display_name": display_name,
        "department": department,
    })
    assert response.status_code == 200, f"OTP send failed: {response.get_json()}"

    otp_token = response.get_json()["otp_token"]
    otp_code = sent_otps[0]["otp_code"]

    # Verify OTP
    response = client.post("/api/v1/auth/register/verify", json={
        "otp_token": otp_token,
        "otp_code": otp_code,
    })
    assert response.status_code == 200

    # Complete registration
    response = client.post("/api/v1/auth/register/complete", json={
        "otp_token": otp_token,
        "email": email,
        "usn": usn,
        "display_name": display_name,
        "password": "SecurePass123!",
        "password_confirm": "SecurePass123!",
    })
    assert response.status_code == 201
    assert response.get_json()["user"]["department"] == department


def test_registration_without_department_when_roster_disabled(client, db, monkeypatch):
    """
    Test that registration works without department when roster check is disabled.
    """
    from app.utils.email import email_service

    StudentRoster.query.delete()
    db.session.commit()

    usn = "4KM23AI010"
    email = "nodept.test@test.edu"
    display_name = "No Dept User"

    sent_otps = []
    monkeypatch.setattr(email_service, "send_otp_email", lambda **kw: (sent_otps.append(kw) or True))

    response = client.post("/api/v1/auth/register/otp", json={
        "usn": usn,
        "email": email,
        "display_name": display_name,
    })
    assert response.status_code == 200, f"OTP send failed: {response.get_json()}"

    otp_token = response.get_json()["otp_token"]
    otp_code = sent_otps[0]["otp_code"]

    # Verify OTP
    response = client.post("/api/v1/auth/register/verify", json={
        "otp_token": otp_token,
        "otp_code": otp_code,
    })
    assert response.status_code == 200

    # Complete registration
    response = client.post("/api/v1/auth/register/complete", json={
        "otp_token": otp_token,
        "email": email,
        "usn": usn,
        "display_name": display_name,
        "password": "SecurePass123!",
        "password_confirm": "SecurePass123!",
    })
    assert response.status_code == 201
    data = response.get_json()
    assert data["user"]["department"] is None


def test_registration_invalid_usn_format_rejected(client, db):
    """
    Test that invalid USN format is rejected even when roster check is disabled.
    """
    response = client.post("/api/v1/auth/register/otp", json={
        "usn": "INVALID123",
        "email": "test@test.edu",
        "display_name": "Test User",
    })
    assert response.status_code == 400
    assert "Invalid USN format" in response.get_json()["message"]


def test_registration_duplicate_email_rejected(client, db, monkeypatch):
    """
    Test that duplicate email is rejected during registration.
    """

    usn1 = "4KM23AI011"
    usn2 = "4KM23AI012"
    email = "duplicate@example.com"
    password = "SecurePass123!"

    sent_otps = []
    monkeypatch.setattr(email_service, "send_otp_email", lambda **kw: (sent_otps.append(kw) or True))

    # First registration
    response = client.post("/api/v1/auth/register/otp", json={
        "usn": usn1,
        "email": email,
        "display_name": "First User",
    })
    assert response.status_code == 200
    otp_token1 = response.get_json()["otp_token"]
    otp_code1 = sent_otps[0]["otp_code"]

    client.post("/api/v1/auth/register/verify", json={
        "otp_token": otp_token1,
        "otp_code": otp_code1,
    })

    client.post("/api/v1/auth/register/complete", json={
        "otp_token": otp_token1,
        "email": email,
        "usn": usn1,
        "display_name": "First User",
        "password": password,
        "password_confirm": password,
    })

    # Second registration with same email
    sent_otps.clear()
    response = client.post("/api/v1/auth/register/otp", json={
        "usn": usn2,
        "email": email,
        "display_name": "Second User",
    })
    assert response.status_code == 409
    assert "Email already registered" in response.get_json()["message"]


def test_registration_duplicate_usn_rejected(client, db, monkeypatch):
    """
    Test that duplicate USN is rejected during registration.
    """

    usn = "4KM23AI013"
    email1 = "user1@example.com"
    email2 = "user2@example.com"
    password = "SecurePass123!"

    sent_otps = []
    monkeypatch.setattr(email_service, "send_otp_email", lambda **kw: (sent_otps.append(kw) or True))

    # First registration
    response = client.post("/api/v1/auth/register/otp", json={
        "usn": usn,
        "email": email1,
        "display_name": "User 1",
    })
    assert response.status_code == 200
    otp_token1 = response.get_json()["otp_token"]
    otp_code1 = sent_otps[0]["otp_code"]

    client.post("/api/v1/auth/register/verify", json={
        "otp_token": otp_token1,
        "otp_code": otp_code1,
    })

    client.post("/api/v1/auth/register/complete", json={
        "otp_token": otp_token1,
        "email": email1,
        "usn": usn,
        "display_name": "User 1",
        "password": password,
        "password_confirm": password,
    })

    # Second registration with same USN
    sent_otps.clear()
    response = client.post("/api/v1/auth/register/otp", json={
        "usn": usn,
        "email": email2,
        "display_name": "User 2",
    })
    assert response.status_code == 409
    assert "This USN is already registered" in response.get_json()["message"]


def test_registration_weak_password_rejected(client, db, monkeypatch):
    """
    Test that weak password is rejected.
    """

    usn = "4KM23AI014"
    email = "weakpass@test.edu"

    sent_otps = []
    monkeypatch.setattr(email_service, "send_otp_email", lambda **kw: (sent_otps.append(kw) or True))

    response = client.post("/api/v1/auth/register/otp", json={
        "usn": usn,
        "email": email,
        "display_name": "Weak Pass User",
    })
    assert response.status_code == 200
    otp_token = response.get_json()["otp_token"]
    otp_code = sent_otps[0]["otp_code"]

    client.post("/api/v1/auth/register/verify", json={
        "otp_token": otp_token,
        "otp_code": otp_code,
    })

    # Weak password
    response = client.post("/api/v1/auth/register/complete", json={
        "otp_token": otp_token,
        "email": email,
        "usn": usn,
        "display_name": "Weak Pass User",
        "password": "weak",
        "password_confirm": "weak",
    })
    assert response.status_code == 400
    assert "Password must be at least 8 characters" in response.get_json()["message"]


def test_registration_password_mismatch_rejected(client, db, monkeypatch):
    """
    Test that password confirmation mismatch is rejected.
    """

    usn = "4KM23AI015"
    email = "mismatch@test.edu"

    sent_otps = []
    monkeypatch.setattr(email_service, "send_otp_email", lambda **kw: (sent_otps.append(kw) or True))

    response = client.post("/api/v1/auth/register/otp", json={
        "usn": usn,
        "email": email,
        "display_name": "Mismatch User",
    })
    assert response.status_code == 200
    otp_token = response.get_json()["otp_token"]
    otp_code = sent_otps[0]["otp_code"]

    client.post("/api/v1/auth/register/verify", json={
        "otp_token": otp_token,
        "otp_code": otp_code,
    })

    response = client.post("/api/v1/auth/register/complete", json={
        "otp_token": otp_token,
        "email": email,
        "usn": usn,
        "display_name": "Mismatch User",
        "password": "SecurePass123!",
        "password_confirm": "DifferentPass123!",
    })
    assert response.status_code == 400
    assert "Passwords do not match" in response.get_json()["message"]
