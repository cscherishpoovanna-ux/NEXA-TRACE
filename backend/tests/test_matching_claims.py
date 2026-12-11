"""Tests for matching and claims API endpoints."""
import pytest
from app.models.report import Report, ReportStatus
from app.models.matching import MatchingConfigVersion, ReportMatch
from app.models.report import Claim, ClaimStatus
from app.models.user import UserRole
from tests.conftest import ADMIN_TEST_PASSWORD, unique_usn


@pytest.fixture
def password():
    return "Password123!"


@pytest.fixture
def matching_config(db):
    """Create a matching configuration for testing."""
    config = MatchingConfigVersion(
        version_name="v1.0",
        weight_name=1.0,
        weight_description=0.5,
        weight_category=0.8,
        weight_location=0.7,
        weight_color=0.3,
        weight_brand=0.4,
        threshold_auto_approve=85.0,
        threshold_review=70.0,
        threshold_hidden=40.0,
        is_active=True,
    )
    db.session.add(config)
    db.session.commit()
    return config


# === Matching Endpoint Tests ===

def test_list_matching_configs_returns_active(app, db, matching_config, create_demo_user, password):
    """Test GET /matching returns active configuration."""
    client = app.test_client()
    profile, auth_user = create_demo_user(
        role=UserRole.STAFF,
        password=password,
        usn=unique_usn()
    )

    login_resp = client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    rv = client.get("/api/v1/matching",
        headers={"X-CSRF-Token": csrf_token})
    assert rv.status_code == 200
    data = rv.get_json()
    assert "active_config" in data
    assert data["active_config"]["version_name"] == "v1.0"
    assert data["active_config"]["is_active"] is True


def test_list_matching_configs_no_config(app, db, create_demo_user, password):
    """Test GET /matching returns null when no config exists."""
    client = app.test_client()
    profile, auth_user = create_demo_user(
        role=UserRole.STAFF,
        password=password,
        usn=unique_usn()
    )

    # Ensure no matching configs exist
    MatchingConfigVersion.query.delete()
    db.session.commit()

    login_resp = client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    rv = client.get("/api/v1/matching",
        headers={"X-CSRF-Token": csrf_token})
    assert rv.status_code == 200
    data = rv.get_json()
    assert data["active_config"] is None


def test_run_matching_for_found_report(
    app, db, matching_config, create_demo_user, password, admin_user
):
    """Test POST /matching/run/<id> creates matches for a FOUND report."""
    client = app.test_client()

    # Get admin user
    admin_profile, admin_auth = admin_user

    # Login as ADMIN
    login_resp = client.post("/api/v1/auth/login", json={
        "email": admin_profile.email,
        "password": ADMIN_TEST_PASSWORD
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Create a LOST report to match against
    lost_report = Report(
        item_name="Red Bicycle",
        description="A red mountain bicycle",
        report_type="LOST",
        status=ReportStatus.ACTIVE,
    )
    db.session.add(lost_report)
    db.session.commit()

    # Create a FOUND report
    found_report = Report(
        item_name="Red Bicycle",
        description="A red mountain bicycle",
        report_type="FOUND",
        status=ReportStatus.ACTIVE,
    )
    db.session.add(found_report)
    db.session.commit()

    rv = client.post(
        f"/api/v1/matching/run/{found_report.id}",
        headers={"X-CSRF-Token": csrf_token}
    )
    assert rv.status_code == 200
    data = rv.get_json()
    assert data["found_report_id"] == found_report.id
    assert data["matches_count"] == 1
    assert len(data["matches"]) == 1
    assert data["matches"][0]["lost_report_id"] == lost_report.id


def test_run_matching_not_found_report(
    app, db, matching_config, create_demo_user, password, admin_user
):
    """Test POST /matching/run returns 404 for invalid report ID."""
    client = app.test_client()
    admin_profile, admin_auth = admin_user

    login_resp = client.post("/api/v1/auth/login", json={
        "email": admin_profile.email,
        "password": ADMIN_TEST_PASSWORD
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    rv = client.post(
        "/api/v1/matching/run/99999",
        headers={"X-CSRF-Token": csrf_token}
    )
    assert rv.status_code == 404


def test_run_matching_non_found_report(
    app, db, matching_config, create_demo_user, password, admin_user
):
    """Test POST /matching/run returns 404 for non-FOUND report."""
    client = app.test_client()
    admin_profile, admin_auth = admin_user

    login_resp = client.post("/api/v1/auth/login", json={
        "email": admin_profile.email,
        "password": ADMIN_TEST_PASSWORD
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Create a LOST report
    lost_report = Report(
        item_name="Red Bicycle",
        description="A red mountain bicycle",
        report_type="LOST",
        status=ReportStatus.ACTIVE,
    )
    db.session.add(lost_report)
    db.session.commit()

    rv = client.post(
        f"/api/v1/matching/run/{lost_report.id}",
        headers={"X-CSRF-Token": csrf_token}
    )
    assert rv.status_code == 404


# === Claims Endpoint Tests ===

def test_list_claims_student_sees_own(
    app, db, create_demo_user, password
):
    """Test STUDENT can only see their own claims."""
    client = app.test_client()

    # Create student user
    profile, auth_user = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    # Create a FOUND report
    found_report = Report(
        item_name="Black Wallet",
        description="Leather wallet with cards",
        report_type="FOUND",
        status=ReportStatus.ACTIVE,
    )
    db.session.add(found_report)
    db.session.commit()

    # Create a claim owned by student
    claim = Claim(
        report_id=found_report.id,
        claimant_id=profile.id,
        status=ClaimStatus.PENDING,
    )
    db.session.add(claim)
    db.session.commit()

    login_resp = client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    rv = client.get("/api/v1/claims",
        headers={"X-CSRF-Token": csrf_token})
    assert rv.status_code == 200
    data = rv.get_json()
    assert len(data["claims"]) == 1
    assert data["claims"][0]["claimant_id"] == profile.id


def test_list_claims_staff_sees_all(
    app, db, create_demo_user, password, admin_user
):
    """Test STAFF can see all claims."""
    client = app.test_client()
    admin_profile, admin_auth = admin_user

    # Login as STAFF (admin_user returns ADMIN role)
    login_resp = client.post("/api/v1/auth/login", json={
        "email": admin_profile.email,
        "password": ADMIN_TEST_PASSWORD
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Create a FOUND report
    found_report = Report(
        item_name="Black Wallet",
        description="Leather wallet with cards",
        report_type="FOUND",
        status=ReportStatus.ACTIVE,
    )
    db.session.add(found_report)
    db.session.commit()

    # Create claims for different users
    student_profile, _ = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    claim1 = Claim(
        report_id=found_report.id,
        claimant_id=student_profile.id,
        status=ClaimStatus.PENDING,
    )
    claim2 = Claim(
        report_id=found_report.id,
        claimant_id=admin_profile.id,
        status=ClaimStatus.PENDING,
    )
    db.session.add_all([claim1, claim2])
    db.session.commit()

    rv = client.get("/api/v1/claims",
        headers={"X-CSRF-Token": csrf_token})
    assert rv.status_code == 200
    data = rv.get_json()
    assert len(data["claims"]) == 2


def test_create_claim_success(app, client, db, create_demo_user, matching_config):
    """Test user can create a claim."""
    profile, auth_user = create_demo_user(
        role=UserRole.STUDENT,
        password="Password123!",
        usn=unique_usn()
    )

    # Create a FOUND report
    found_report = Report(
        item_name="Black Wallet",
        description="Leather wallet with cards",
        report_type="FOUND",
        status=ReportStatus.ACTIVE,
    )
    db.session.add(found_report)
    db.session.commit()

    login_resp = client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": "Password123!"
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    rv = client.post(
        "/api/v1/claims",
        json={"report_id": found_report.id, "claim_note": "This is my wallet"},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert rv.status_code == 201
    data = rv.get_json()
    assert data["message"] == "Claim created successfully"
    assert data["claim"]["status"] == "PENDING"


def test_create_claim_missing_report_id(
    app, db, create_demo_user, password
):
    """Test claim creation fails without report_id."""
    client = app.test_client()
    profile, auth_user = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    login_resp = client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    rv = client.post(
        "/api/v1/claims",
        json={"claim_note": "Test"},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert rv.status_code == 400


def test_create_claim_report_not_found(
    app, db, create_demo_user, password
):
    """Test claim creation fails for non-existent report."""
    client = app.test_client()
    profile, auth_user = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    login_resp = client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    rv = client.post(
        "/api/v1/claims",
        json={"report_id": 99999},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert rv.status_code == 404


def test_create_claim_non_found_report(
    app, db, create_demo_user, password
):
    """Test claim creation fails for non-FOUND report."""
    client = app.test_client()

    profile, auth_user = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    # Create a LOST report
    lost_report = Report(
        item_name="Red Bicycle",
        description="A red mountain bicycle",
        report_type="LOST",
        status=ReportStatus.ACTIVE,
    )
    db.session.add(lost_report)
    db.session.commit()

    login_resp = client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    rv = client.post(
        "/api/v1/claims",
        json={"report_id": lost_report.id},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert rv.status_code == 400


def test_create_claim_duplicate(
    app, db, create_demo_user, password
):
    """Test claim creation fails if user already has a claim."""
    client = app.test_client()

    profile, auth_user = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    # Create a FOUND report
    found_report = Report(
        item_name="Black Wallet",
        description="Leather wallet with cards",
        report_type="FOUND",
        status=ReportStatus.ACTIVE,
    )
    db.session.add(found_report)
    db.session.commit()

    login_resp = client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Create first claim
    claim1 = Claim(
        report_id=found_report.id,
        claimant_id=profile.id,
        status=ClaimStatus.PENDING,
    )
    db.session.add(claim1)
    db.session.commit()

    # Try to create duplicate
    rv = client.post(
        "/api/v1/claims",
        json={"report_id": found_report.id, "claim_note": "Another claim"},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert rv.status_code == 400


def test_update_claim_approve(
    app, db, create_demo_user, password, admin_user
):
    """Test staff can approve a claim."""
    client = app.test_client()
    admin_profile, admin_auth = admin_user

    login_resp = client.post("/api/v1/auth/login", json={
        "email": admin_profile.email,
        "password": ADMIN_TEST_PASSWORD
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Create a FOUND report
    found_report = Report(
        item_name="Black Wallet",
        description="Leather wallet with cards",
        report_type="FOUND",
        status=ReportStatus.ACTIVE,
    )
    db.session.add(found_report)
    db.session.commit()

    # Create student user
    student_profile, _ = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    claim = Claim(
        report_id=found_report.id,
        claimant_id=student_profile.id,
        status=ClaimStatus.PENDING,
    )
    db.session.add(claim)
    db.session.commit()

    rv = client.patch(
        f"/api/v1/claims/{claim.id}",
        json={"status": "APPROVED", "reviewer_note": "Claim approved"},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert rv.status_code == 200
    data = rv.get_json()
    assert data["claim"]["status"] == "APPROVED"
    assert data["claim"]["handover_at"] is not None


def test_update_claim_reject(
    app, db, create_demo_user, password, admin_user
):
    """Test staff can reject a claim."""
    client = app.test_client()
    admin_profile, admin_auth = admin_user

    login_resp = client.post("/api/v1/auth/login", json={
        "email": admin_profile.email,
        "password": ADMIN_TEST_PASSWORD
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Create a FOUND report
    found_report = Report(
        item_name="Black Wallet",
        description="Leather wallet with cards",
        report_type="FOUND",
        status=ReportStatus.ACTIVE,
    )
    db.session.add(found_report)
    db.session.commit()

    # Create student user
    student_profile, _ = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    claim = Claim(
        report_id=found_report.id,
        claimant_id=student_profile.id,
        status=ClaimStatus.PENDING,
    )
    db.session.add(claim)
    db.session.commit()

    rv = client.patch(
        f"/api/v1/claims/{claim.id}",
        json={"status": "REJECTED", "reviewer_note": "Claim rejected"},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert rv.status_code == 200
    data = rv.get_json()
    assert data["claim"]["status"] == "REJECTED"


def test_update_claim_not_found(app, db, admin_user):
    """Test updating non-existent claim returns 404."""
    client = app.test_client()
    admin_profile, admin_auth = admin_user

    login_resp = client.post("/api/v1/auth/login", json={
        "email": admin_profile.email,
        "password": ADMIN_TEST_PASSWORD
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    rv = client.patch(
        "/api/v1/claims/99999",
        json={"status": "APPROVED"},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert rv.status_code == 404


def test_update_claim_invalid_status(
    app, db, create_demo_user, password, admin_user
):
    """Test updating claim with invalid status returns 400."""
    client = app.test_client()
    admin_profile, admin_auth = admin_user

    login_resp = client.post("/api/v1/auth/login", json={
        "email": admin_profile.email,
        "password": ADMIN_TEST_PASSWORD
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Create a FOUND report
    found_report = Report(
        item_name="Black Wallet",
        description="Leather wallet with cards",
        report_type="FOUND",
        status=ReportStatus.ACTIVE,
    )
    db.session.add(found_report)
    db.session.commit()

    # Create student user
    student_profile, _ = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    claim = Claim(
        report_id=found_report.id,
        claimant_id=student_profile.id,
        status=ClaimStatus.PENDING,
    )
    db.session.add(claim)
    db.session.commit()

    rv = client.patch(
        f"/api/v1/claims/{claim.id}",
        json={"status": "INVALID"},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert rv.status_code == 400