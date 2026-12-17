"""
Tests for handover functionality - SHA-256 token hashing, confirmation, expiration, and authorization.
Comprehensive HTTP-level tests covering all security scenarios.
"""

import pytest
from datetime import UTC, datetime, timedelta

from app import db
from app.models.handover import Handover, HandoverStatus
from app.models.report import Claim, ClaimStatus, Report, ReportStatus, ReportType
from app.models.category import Category
from app.models.location import Location, Building
from tests.conftest import ADMIN_TEST_PASSWORD, unique_usn
from app.models.user import UserRole


# === Token Hashing Tests ===

def test_hash_token_returns_64_char_hex_string():
    """Hash token should return a 64-character hex string (SHA-256)."""
    token = Handover.generate_token()
    token_hash = Handover.hash_token(token)

    assert len(token_hash) == 64
    assert all(c in '0123456789abcdef' for c in token_hash)


def test_hash_token_is_deterministic():
    """Same token should produce same hash."""
    token = "test_token_123"
    hash1 = Handover.hash_token(token)
    hash2 = Handover.hash_token(token)

    assert hash1 == hash2


def test_hash_token_produces_unique_hashes():
    """Different tokens should produce different hashes."""
    token1 = Handover.generate_token()
    token2 = Handover.generate_token()

    hash1 = Handover.hash_token(token1)
    hash2 = Handover.hash_token(token2)

    assert hash1 != hash2


def test_verify_token_correct():
    """verify_token should return True for correct token."""
    token = "test_token_abc123"
    token_hash = Handover.hash_token(token)

    result = Handover.verify_token(token_hash, token)

    assert result is True


def test_verify_token_incorrect():
    """verify_token should return False for incorrect token."""
    token = "test_token_abc123"
    wrong_token = "wrong_token_xyz789"
    token_hash = Handover.hash_token(token)

    result = Handover.verify_token(token_hash, wrong_token)

    assert result is False


def test_generate_token_has_sufficient_entropy():
    """Generated token should have high entropy (256 bits)."""
    token = Handover.generate_token()

    # Base64url encoded 32 bytes = 43-44 chars
    assert len(token) >= 43


# === Handover Model Creation Tests ===

def test_create_handover(db):
    """Should be able to create a handover record."""
    handover = Handover(
        claim_id=1,
        token_hash=Handover.hash_token("test_token"),
        expires_at=datetime.now(UTC) + timedelta(hours=24),
        status=HandoverStatus.PENDING
    )
    db.session.add(handover)
    db.session.commit()

    assert handover.id is not None
    assert handover.claim_id == 1
    assert handover.status == HandoverStatus.PENDING


def test_handover_token_hash_unique_constraint(db):
    """Token hash should be unique."""
    hash_value = Handover.hash_token("test_token")

    handover1 = Handover(
        claim_id=1,
        token_hash=hash_value,
        expires_at=datetime.now(UTC) + timedelta(hours=24),
        status=HandoverStatus.PENDING
    )
    db.session.add(handover1)
    db.session.commit()

    handover2 = Handover(
        claim_id=2,
        token_hash=hash_value,
        expires_at=datetime.now(UTC) + timedelta(hours=24),
        status=HandoverStatus.PENDING
    )

    with pytest.raises(Exception):  # IntegrityError
        db.session.add(handover2)
        db.session.commit()


# === Handover Expiration Tests ===

def test_is_expired_returns_false_for_valid_token(db):
    """is_expired should return False for non-expired token."""
    handover = Handover(
        claim_id=1,
        token_hash=Handover.hash_token("test_token"),
        expires_at=datetime.now(UTC) + timedelta(hours=12),
        status=HandoverStatus.PENDING
    )
    db.session.add(handover)
    db.session.commit()

    assert handover.is_expired() is False


def test_is_expired_returns_true_for_expired_token(db):
    """is_expired should return True for expired token."""
    handover = Handover(
        claim_id=1,
        token_hash=Handover.hash_token("test_token"),
        expires_at=datetime.now(UTC) - timedelta(minutes=5),
        status=HandoverStatus.PENDING
    )
    db.session.add(handover)
    db.session.commit()

    assert handover.is_expired() is True


# === Handover Status Tests ===

def test_is_valid_for_confirmation_pending(db):
    """PENDING status should be valid for confirmation."""
    handover = Handover(
        claim_id=1,
        token_hash=Handover.hash_token("test_token"),
        expires_at=datetime.now(UTC) + timedelta(hours=24),
        status=HandoverStatus.PENDING
    )
    db.session.add(handover)
    db.session.commit()

    assert handover.is_valid_for_confirmation() is True


def test_is_valid_for_confirmation_confirmed(db):
    """CONFIRMED status should not be valid for confirmation."""
    handover = Handover(
        claim_id=1,
        token_hash=Handover.hash_token("test_token"),
        expires_at=datetime.now(UTC) + timedelta(hours=24),
        status=HandoverStatus.CONFIRMED
    )
    db.session.add(handover)
    db.session.commit()

    assert handover.is_valid_for_confirmation() is False


def test_is_valid_for_confirmation_expired(db):
    """EXPIRED status should not be valid for confirmation."""
    handover = Handover(
        claim_id=1,
        token_hash=Handover.hash_token("test_token"),
        expires_at=datetime.now(UTC) - timedelta(hours=1),
        status=HandoverStatus.EXPIRED
    )
    db.session.add(handover)
    db.session.commit()

    assert handover.is_valid_for_confirmation() is False


# === Handover Direct Lookup Tests ===

def test_query_by_token_hash_finds_pending_handover(db):
    """Should be able to query handover by token_hash directly for O(1) lookup."""
    token = Handover.generate_token()
    token_hash = Handover.hash_token(token)

    handover = Handover(
        claim_id=1,
        token_hash=token_hash,
        expires_at=datetime.now(UTC) + timedelta(hours=24),
        status=HandoverStatus.PENDING
    )
    db.session.add(handover)
    db.session.commit()

    # Direct lookup by hashed token
    found = Handover.query.filter_by(token_hash=token_hash).first()

    assert found is not None
    assert found.id == handover.id


def test_query_by_token_hash_returns_none_for_invalid_hash(db):
    """Query by invalid hash should return None."""
    invalid_hash = "0" * 64

    found = Handover.query.filter_by(token_hash=invalid_hash).first()

    assert found is None


def test_query_by_token_hash_finds_expired_handover(db):
    """Query by token_hash should still find expired handovers."""
    token = Handover.generate_token()
    token_hash = Handover.hash_token(token)

    handover = Handover(
        claim_id=1,
        token_hash=token_hash,
        expires_at=datetime.now(UTC) - timedelta(hours=1),
        status=HandoverStatus.EXPIRED
    )
    db.session.add(handover)
    db.session.commit()

    # Expired handovers are still queryable by hash
    found = Handover.query.filter_by(token_hash=token_hash).first()

    assert found is not None
    assert found.status == HandoverStatus.EXPIRED


# === HTTP-Level Integration Tests for Handover Confirm Endpoint ===

def _login_user(client, email, password):
    """Helper to login and return CSRF token."""
    login_resp = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": password
    })
    return login_resp.get_json().get("csrf_token")


def _create_test_setup(db, create_demo_user, reporter_usn, other_usn):
    """Create common test setup: building, location, category, found report, claim, handover."""
    # Create building, location and category
    building = Building(name="Library Building", code="LIB")
    db.session.add(building)
    db.session.commit()

    location = Location(name="Library Main Hall", building_id=building.id)
    category = Category(name="Wallet", slug="wallet")
    db.session.add(location)
    db.session.add(category)
    db.session.commit()

    # Create reporter
    reporter, _ = create_demo_user(
        role=UserRole.STUDENT,
        password="Password123!",
        usn=reporter_usn
    )

    # Create a found report
    found_report = Report(
        report_type=ReportType.FOUND,
        item_name="Red Wallet",
        description="Black leather wallet with cards",
        category_id=category.id,
        location_id=location.id,
        status=ReportStatus.ACTIVE,
        reporter_id=reporter.id
    )
    db.session.add(found_report)
    db.session.commit()

    # Create a claim (claimer = reporter for testing)
    claim = Claim(
        report_id=found_report.id,
        claimant_id=reporter.id,
        status=ClaimStatus.APPROVED,
        ownership_verification_answer="my driver's license"
    )
    db.session.add(claim)
    db.session.commit()

    # Create handover
    token = Handover.generate_token()
    handover = Handover(
        claim_id=claim.id,
        token_hash=Handover.hash_token(token),
        expires_at=datetime.now(UTC) + timedelta(hours=24),
        status=HandoverStatus.PENDING
    )
    db.session.add(handover)
    db.session.commit()

    return reporter, token, claim, found_report


def test_confirm_handover_success(app, db, create_demo_user):
    """Test successful handover confirmation by authorized user (claimant)."""
    client = app.test_client()

    reporter, token, claim, found_report = _create_test_setup(
        db, create_demo_user, "4KM23AI001", "4KM23AI002"
    )

    # Login as reporter (who is also the claimant)
    csrf_token = _login_user(client, reporter.email, "Password123!")

    # Confirm handover
    resp = client.post(
        "/api/v1/handover/confirm",
        json={"token": token},
        headers={"X-CSRF-Token": csrf_token}
    )

    assert resp.status_code == 200
    data = resp.get_json()
    assert data["message"] == "Handover confirmed successfully"
    assert data["claim_id"] == claim.id
    assert data["report_status"] == "RETURNED"
    assert "confirmed_at" in data

    # Verify database state
    db.session.refresh(claim)
    db.session.refresh(found_report)
    handover = Handover.query.filter_by(claim_id=claim.id).first()

    assert handover.status == HandoverStatus.CONFIRMED
    assert handover.confirmed_by_id == reporter.id
    assert claim.handover_at is not None
    assert found_report.status == ReportStatus.RETURNED


def test_confirm_handover_success_reporter(app, db, create_demo_user):
    """Test successful handover confirmation by reporter (finder)."""
    client = app.test_client()

    # Create two users: claimant and reporter (different people)
    claimant, _ = create_demo_user(
        role=UserRole.STUDENT,
        password="Password123!",
        usn="4KM23AI010"
    )

    reporter, _ = create_demo_user(
        role=UserRole.STUDENT,
        password="Password123!",
        usn="4KM23AI011"
    )

    # Create building, location and category
    building = Building(name="Library Building", code="LIB2")
    db.session.add(building)
    db.session.commit()

    location = Location(name="Library Main Hall", building_id=building.id)
    category = Category(name="Wallet", slug="wallet2")
    db.session.add(location)
    db.session.add(category)
    db.session.commit()

    # Create a found report by reporter
    found_report = Report(
        report_type=ReportType.FOUND,
        item_name="Red Wallet",
        description="Black leather wallet with cards",
        category_id=category.id,
        location_id=location.id,
        status=ReportStatus.ACTIVE,
        reporter_id=reporter.id
    )
    db.session.add(found_report)
    db.session.commit()

    # Create a claim by claimant
    claim = Claim(
        report_id=found_report.id,
        claimant_id=claimant.id,
        status=ClaimStatus.APPROVED,
        ownership_verification_answer="my driver's license"
    )
    db.session.add(claim)
    db.session.commit()

    # Create handover
    token = Handover.generate_token()
    handover = Handover(
        claim_id=claim.id,
        token_hash=Handover.hash_token(token),
        expires_at=datetime.now(UTC) + timedelta(hours=24),
        status=HandoverStatus.PENDING
    )
    db.session.add(handover)
    db.session.commit()

    # Login as reporter (the finder)
    csrf_token = _login_user(client, reporter.email, "Password123!")

    # Confirm handover - reporter can confirm as finder
    resp = client.post(
        "/api/v1/handover/confirm",
        json={"token": token},
        headers={"X-CSRF-Token": csrf_token}
    )

    assert resp.status_code == 200
    data = resp.get_json()
    assert data["message"] == "Handover confirmed successfully"
    assert data["claim_id"] == claim.id
    assert data["report_status"] == "RETURNED"


def test_confirm_handover_success_reviewer(app, db, create_demo_user, admin_user):
    """Test successful handover confirmation by reviewer (admin who approved claim)."""
    client = app.test_client()

    reporter, token, claim, found_report = _create_test_setup(
        db, create_demo_user, "4KM23AI020", "4KM23AI021"
    )

    # Set reviewer to admin
    admin_profile, _ = admin_user
    claim.reviewer_id = admin_profile.id
    claim.reviewed_at = datetime.now(UTC)
    db.session.commit()

    # Login as admin (reviewer)
    csrf_token = _login_user(client, admin_profile.email, ADMIN_TEST_PASSWORD)

    # Confirm handover - reviewer can confirm
    resp = client.post(
        "/api/v1/handover/confirm",
        json={"token": token},
        headers={"X-CSRF-Token": csrf_token}
    )

    assert resp.status_code == 200
    data = resp.get_json()
    assert data["message"] == "Handover confirmed successfully"
    assert data["claim_id"] == claim.id


def test_confirm_handover_missing_token(app, db, create_demo_user):
    """Test handover confirmation without token returns 400."""
    client = app.test_client()

    reporter, _ = create_demo_user(
        role=UserRole.STUDENT,
        password="Password123!",
        usn="4KM23AI003"
    )

    csrf_token = _login_user(client, reporter.email, "Password123!")

    resp = client.post(
        "/api/v1/handover/confirm",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )

    assert resp.status_code == 400
    assert "token is required" in resp.get_json()["message"].lower()


def test_confirm_handover_invalid_token(app, db, create_demo_user):
    """Test handover confirmation with completely invalid token returns 400 (not 404 for security)."""
    client = app.test_client()

    reporter, _ = create_demo_user(
        role=UserRole.STUDENT,
        password="Password123!",
        usn="4KM23AI004"
    )

    csrf_token = _login_user(client, reporter.email, "Password123!")

    resp = client.post(
        "/api/v1/handover/confirm",
        json={"token": "invalid_token_for_sure"},
        headers={"X-CSRF-Token": csrf_token}
    )

    assert resp.status_code == 400
    assert "invalid token" in resp.get_json()["message"].lower()


def test_confirm_handover_already_confirmed(app, db, create_demo_user):
    """Test handover confirmation for already confirmed handover returns 400."""
    client = app.test_client()

    reporter, _ = create_demo_user(
        role=UserRole.STUDENT,
        password="Password123!",
        usn="4KM23AI005"
    )

    csrf_token = _login_user(client, reporter.email, "Password123!")

    # Create already-confirmed handover directly
    token = Handover.generate_token()
    handover = Handover(
        claim_id=1,
        token_hash=Handover.hash_token(token),
        expires_at=datetime.now(UTC) + timedelta(hours=24),
        status=HandoverStatus.CONFIRMED
    )
    db.session.add(handover)
    db.session.commit()

    resp = client.post(
        "/api/v1/handover/confirm",
        json={"token": token},
        headers={"X-CSRF-Token": csrf_token}
    )

    assert resp.status_code == 400
    assert "already completed" in resp.get_json()["message"].lower()


def test_confirm_handover_expired_token(app, db, create_demo_user):
    """Test handover confirmation with expired token returns 400."""
    client = app.test_client()

    reporter, _ = create_demo_user(
        role=UserRole.STUDENT,
        password="Password123!",
        usn="4KM23AI006"
    )

    csrf_token = _login_user(client, reporter.email, "Password123!")

    # Create expired handover
    token = Handover.generate_token()
    handover = Handover(
        claim_id=1,
        token_hash=Handover.hash_token(token),
        expires_at=datetime.now(UTC) - timedelta(hours=1),
        status=HandoverStatus.PENDING  # Will be auto-updated to EXPIRED on check
    )
    db.session.add(handover)
    db.session.commit()

    resp = client.post(
        "/api/v1/handover/confirm",
        json={"token": token},
        headers={"X-CSRF-Token": csrf_token}
    )

    assert resp.status_code == 400
    data = resp.get_json()
    assert "expired" in data["message"].lower()

    # Verify status was updated to EXPIRED
    db.session.refresh(handover)
    assert handover.status == HandoverStatus.EXPIRED


def test_confirm_handover_unauthorized_user(app, db, create_demo_user):
    """Test that unauthorized user (not claimant, reporter, or reviewer) cannot confirm handover."""
    client = app.test_client()

    # Create reporter (who owns the found report)
    reporter, _ = create_demo_user(
        role=UserRole.STUDENT,
        password="Password123!",
        usn="4KM23AI007"
    )

    # Create claimant (who made the claim)
    claimant, _ = create_demo_user(
        role=UserRole.STUDENT,
        password="Password123!",
        usn="4KM23AI008"
    )

    # Create other user (neither claimant nor reporter)
    other_user, _ = create_demo_user(
        role=UserRole.STUDENT,
        password="Password123!",
        usn="4KM23AI009"
    )

    # Create building, category and location
    building = Building(name="Library Building", code="LIB3")
    db.session.add(building)
    db.session.commit()

    category = Category(name="Wallet", slug="wallet3")
    location = Location(name="Library", building_id=building.id)
    db.session.add(category)
    db.session.add(location)
    db.session.commit()

    # Create found report owned by reporter
    found_report = Report(
        report_type=ReportType.FOUND,
        item_name="Red Wallet",
        description="Test wallet",
        category_id=category.id,
        location_id=location.id,
        status=ReportStatus.ACTIVE,
        reporter_id=reporter.id
    )
    db.session.add(found_report)
    db.session.commit()

    # Create claim by claimant
    claim = Claim(
        report_id=found_report.id,
        claimant_id=claimant.id,
        status=ClaimStatus.APPROVED
    )
    db.session.add(claim)
    db.session.commit()

    # Create handover
    token = Handover.generate_token()
    handover = Handover(
        claim_id=claim.id,
        token_hash=Handover.hash_token(token),
        expires_at=datetime.now(UTC) + timedelta(hours=24),
        status=HandoverStatus.PENDING
    )
    db.session.add(handover)
    db.session.commit()

    # Login as OTHER user (not claimant, not reporter, not reviewer)
    csrf_token = _login_user(client, other_user.email, "Password123!")

    resp = client.post(
        "/api/v1/handover/confirm",
        json={"token": token},
        headers={"X-CSRF-Token": csrf_token}
    )

    # Should be forbidden (403) - unauthorized user
    assert resp.status_code == 403
    assert "not authorized" in resp.get_json()["message"].lower()


def test_confirm_handover_missing_csrf(app, db, create_demo_user):
    """Test that CSRF protection works - missing CSRF token returns 403."""
    client = app.test_client()

    reporter, token, claim, found_report = _create_test_setup(
        db, create_demo_user, "4KM23AI012", "4KM23AI013"
    )

    # Login to get session
    _login_user(client, reporter.email, "Password123!")

    # Try without CSRF token
    resp = client.post(
        "/api/v1/handover/confirm",
        json={"token": token}
        # No X-CSRF-Token header
    )

    assert resp.status_code == 403
    assert "csrf" in resp.get_json()["message"].lower()


def test_confirm_handover_invalid_csrf(app, db, create_demo_user):
    """Test that invalid CSRF token returns 403."""
    client = app.test_client()

    reporter, token, claim, found_report = _create_test_setup(
        db, create_demo_user, "4KM23AI014", "4KM23AI015"
    )

    # Login to get session
    _login_user(client, reporter.email, "Password123!")

    # Try with invalid CSRF token
    resp = client.post(
        "/api/v1/handover/confirm",
        json={"token": token},
        headers={"X-CSRF-Token": "invalid_csrf_token"}
    )

    assert resp.status_code == 403
    assert "csrf" in resp.get_json()["message"].lower()


def test_confirm_handover_unauthenticated(app, db, create_demo_user):
    """Test that unauthenticated user cannot confirm handover (returns 401 before CSRF check)."""
    client = app.test_client()

    reporter, token, claim, found_report = _create_test_setup(
        db, create_demo_user, "4KM23AI016", "4KM23AI017"
    )

    # No login - try to confirm
    resp = client.post(
        "/api/v1/handover/confirm",
        json={"token": token},
        headers={"X-CSRF-Token": "some_token"}
    )

    assert resp.status_code == 401
    assert "authentication required" in resp.get_json()["message"].lower()


def test_confirm_handover_updates_report_status(app, db, create_demo_user):
    """Test that successful handover updates report status to RETURNED."""
    client = app.test_client()

    reporter, token, claim, found_report = _create_test_setup(
        db, create_demo_user, "4KM23AI018", "4KM23AI019"
    )

    csrf_token = _login_user(client, reporter.email, "Password123!")

    # Verify initial status
    assert found_report.status == ReportStatus.ACTIVE
    assert claim.handover_at is None

    # Confirm handover
    resp = client.post(
        "/api/v1/handover/confirm",
        json={"token": token},
        headers={"X-CSRF-Token": csrf_token}
    )

    assert resp.status_code == 200

    # Refresh from DB
    db.session.refresh(found_report)
    db.session.refresh(claim)

    # Verify status changes
    assert found_report.status == ReportStatus.RETURNED
    assert claim.handover_at is not None

    # Verify status history was created
    from app.models.report import ReportStatusHistory
    status_history = ReportStatusHistory.query.filter_by(report_id=found_report.id).all()
    assert len(status_history) >= 1
    assert any(sh.to_status == ReportStatus.RETURNED.value for sh in status_history)


def test_confirm_handover_single_use_token(app, db, create_demo_user):
    """Test that token can only be used once (second attempt fails)."""
    client = app.test_client()

    reporter, token, claim, found_report = _create_test_setup(
        db, create_demo_user, "4KM23AI022", "4KM23AI023"
    )

    csrf_token = _login_user(client, reporter.email, "Password123!")

    # First confirmation - should succeed
    resp1 = client.post(
        "/api/v1/handover/confirm",
        json={"token": token},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert resp1.status_code == 200

    # Second confirmation with same token - should fail
    resp2 = client.post(
        "/api/v1/handover/confirm",
        json={"token": token},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert resp2.status_code == 400
    assert "already completed" in resp2.get_json()["message"].lower()


def test_handover_token_generation_endpoint(app, db, create_demo_user, admin_user):
    """Test that handover token generation endpoint works (moderator/admin only)."""
    client = app.test_client()

    # Setup: create claim in APPROVED state
    reporter, _ = create_demo_user(
        role=UserRole.STUDENT,
        password="Password123!",
        usn="4KM23AI030"
    )

    claimant, _ = create_demo_user(
        role=UserRole.STUDENT,
        password="Password123!",
        usn="4KM23AI031"
    )

    building = Building(name="Test Building", code="TST")
    db.session.add(building)
    db.session.commit()

    location = Location(name="Test Location", building_id=building.id)
    category = Category(name="Phone", slug="phone")
    db.session.add(location)
    db.session.add(category)
    db.session.commit()

    found_report = Report(
        report_type=ReportType.FOUND,
        item_name="iPhone 15",
        description="Blue case",
        category_id=category.id,
        location_id=location.id,
        status=ReportStatus.ACTIVE,
        reporter_id=reporter.id
    )
    db.session.add(found_report)
    db.session.commit()

    claim = Claim(
        report_id=found_report.id,
        claimant_id=claimant.id,
        status=ClaimStatus.APPROVED,
        ownership_verification_answer="serial number 12345"
    )
    db.session.add(claim)
    db.session.commit()

    # Login as admin (moderator role required)
    admin_profile, _ = admin_user
    csrf_token = _login_user(client, admin_profile.email, ADMIN_TEST_PASSWORD)

    # Generate handover token
    resp = client.post(
        f"/api/v1/claims/{claim.id}/handover",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )

    assert resp.status_code == 201
    data = resp.get_json()
    assert "token" in data
    assert "expires_at" in data
    assert data["message"] == "Handover token generated"

    # Verify token is valid format (base64url, ~43 chars)
    token = data["token"]
    assert len(token) >= 43

    # Verify handover record created
    handover = Handover.query.filter_by(claim_id=claim.id).first()
    assert handover is not None
    assert handover.status == HandoverStatus.PENDING
    # expires_at is naive UTC in DB; compare with UTC-aware datetime
    assert handover.expires_at.replace(tzinfo=UTC) > datetime.now(UTC)


def test_handover_token_generation_requires_approved_claim(app, db, create_demo_user, admin_user):
    """Test that token generation fails for non-APPROVED claims."""
    client = app.test_client()

    reporter, _ = create_demo_user(
        role=UserRole.STUDENT,
        password="Password123!",
        usn="4KM23AI040"
    )

    claimant, _ = create_demo_user(
        role=UserRole.STUDENT,
        password="Password123!",
        usn="4KM23AI041"
    )

    building = Building(name="Test Building", code="TST2")
    db.session.add(building)
    db.session.commit()

    location = Location(name="Test Location", building_id=building.id)
    category = Category(name="Phone", slug="phone2")
    db.session.add(location)
    db.session.add(category)
    db.session.commit()

    found_report = Report(
        report_type=ReportType.FOUND,
        item_name="iPhone 15",
        description="Blue case",
        category_id=category.id,
        location_id=location.id,
        status=ReportStatus.ACTIVE,
        reporter_id=reporter.id
    )
    db.session.add(found_report)
    db.session.commit()

    # Claim in PENDING status (not APPROVED)
    claim = Claim(
        report_id=found_report.id,
        claimant_id=claimant.id,
        status=ClaimStatus.PENDING,
        ownership_verification_answer="serial number 12345"
    )
    db.session.add(claim)
    db.session.commit()

    admin_profile, _ = admin_user
    csrf_token = _login_user(client, admin_profile.email, ADMIN_TEST_PASSWORD)

    resp = client.post(
        f"/api/v1/claims/{claim.id}/handover",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )

    assert resp.status_code == 400
    assert "approved" in resp.get_json()["message"].lower()


def test_handover_token_generation_prevents_duplicate(app, db, create_demo_user, admin_user):
    """Test that duplicate handover token generation is prevented."""
    client = app.test_client()

    reporter, _ = create_demo_user(
        role=UserRole.STUDENT,
        password="Password123!",
        usn="4KM23AI050"
    )

    claimant, _ = create_demo_user(
        role=UserRole.STUDENT,
        password="Password123!",
        usn="4KM23AI051"
    )

    building = Building(name="Test Building", code="TST3")
    db.session.add(building)
    db.session.commit()

    location = Location(name="Test Location", building_id=building.id)
    category = Category(name="Phone", slug="phone3")
    db.session.add(location)
    db.session.add(category)
    db.session.commit()

    found_report = Report(
        report_type=ReportType.FOUND,
        item_name="iPhone 15",
        description="Blue case",
        category_id=category.id,
        location_id=location.id,
        status=ReportStatus.ACTIVE,
        reporter_id=reporter.id
    )
    db.session.add(found_report)
    db.session.commit()

    claim = Claim(
        report_id=found_report.id,
        claimant_id=claimant.id,
        status=ClaimStatus.APPROVED,
        ownership_verification_answer="serial number 12345"
    )
    db.session.add(claim)
    db.session.commit()

    admin_profile, _ = admin_user
    csrf_token = _login_user(client, admin_profile.email, ADMIN_TEST_PASSWORD)

    # First generation
    resp1 = client.post(
        f"/api/v1/claims/{claim.id}/handover",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert resp1.status_code == 201

    # Second generation should fail (active token exists)
    resp2 = client.post(
        f"/api/v1/claims/{claim.id}/handover",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert resp2.status_code == 400
    assert "already exists" in resp2.get_json()["message"].lower()