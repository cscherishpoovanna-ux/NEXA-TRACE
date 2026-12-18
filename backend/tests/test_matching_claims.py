"""Tests for matching and claims API endpoints."""
import pytest

from app.models.category import Category
from app.models.location import Building, Location
from app.models.matching import MatchingConfigVersion, ReportMatch
from app.models.report import Claim, ClaimStatus, Report, ReportStatus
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
    assert data["active_config"]["version"] == "v1.0"
    assert data["active_config"]["thresholds"]["auto_approve"] == 85.0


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


def test_list_claims_role_reviewer_shows_claims_in_review_queue(
    app, db, create_demo_user, password, admin_user
):
    """Test role=reviewer shows claims for reports needing review."""
    client = app.test_client()
    admin_profile, admin_auth = admin_user

    login_resp = client.post("/api/v1/auth/login", json={
        "email": admin_profile.email,
        "password": ADMIN_TEST_PASSWORD
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Create reports in different statuses
    # Report 1: CLAIM_REQUESTED status - should show claims
    found_report1 = Report(
        item_name="Black Wallet",
        description="Leather wallet",
        report_type="FOUND",
        status=ReportStatus.CLAIM_REQUESTED,
    )
    db.session.add(found_report1)

    # Report 2: ACTIVE status - should NOT show claims
    found_report2 = Report(
        item_name="Red Bicycle",
        description="Mountain bike",
        report_type="FOUND",
        status=ReportStatus.ACTIVE,
    )
    db.session.add(found_report2)

    student_profile, _ = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    # Create claim on report 1 (CLAIM_REQUESTED)
    claim1 = Claim(
        report_id=found_report1.id,
        claimant_id=student_profile.id,
        status=ClaimStatus.PENDING,
    )
    db.session.add(claim1)

    # Create claim on report 2 (ACTIVE)
    claim2 = Claim(
        report_id=found_report2.id,
        claimant_id=admin_profile.id,
        status=ClaimStatus.PENDING,
    )
    db.session.add(claim2)

    db.session.commit()

    # Request with role=reviewer
    rv = client.get("/api/v1/claims?role=reviewer",
        headers={"X-CSRF-Token": csrf_token})
    assert rv.status_code == 200
    data = rv.get_json()
    # Should only see claim1 (claim on CLAIM_REQUESTED report)
    assert len(data["claims"]) == 1
    assert data["claims"][0]["id"] == claim1.id


def test_list_claims_role_reviewer_includes_under_verification(
    app, db, create_demo_user, password, admin_user
):
    """Test role=reviewer shows claims for UNDER_VERIFICATION reports.

    This test specifically verifies the fix for the bug where
    ReportStatus.UNDER_REVIEW was used instead of ReportStatus.UNDER_VERIFICATION.
    """
    client = app.test_client()
    admin_profile, admin_auth = admin_user

    login_resp = client.post("/api/v1/auth/login", json={
        "email": admin_profile.email,
        "password": ADMIN_TEST_PASSWORD
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Create a FOUND report with UNDER_VERIFICATION status
    found_report = Report(
        item_name="Blue Backpack",
        description="Canvas backpack",
        report_type="FOUND",
        status=ReportStatus.UNDER_VERIFICATION,
    )
    db.session.add(found_report)

    student_profile, _ = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    # Create claim on UNDER_VERIFICATION report
    claim = Claim(
        report_id=found_report.id,
        claimant_id=student_profile.id,
        status=ClaimStatus.UNDER_REVIEW,
    )
    db.session.add(claim)
    db.session.commit()

    # Request with role=reviewer should include this claim
    rv = client.get("/api/v1/claims?role=reviewer",
        headers={"X-CSRF-Token": csrf_token})
    assert rv.status_code == 200
    data = rv.get_json()
    assert len(data["claims"]) == 1
    assert data["claims"][0]["id"] == claim.id


def test_list_claims_role_my_claims_filters_by_claimant(
    app, db, create_demo_user, password, admin_user
):
    """Test role=my-claims shows only claims by current user."""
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
        description="Leather wallet",
        report_type="FOUND",
        status=ReportStatus.ACTIVE,
    )
    db.session.add(found_report)
    db.session.commit()

    student_profile, _ = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    # Create claim by admin
    claim_admin = Claim(
        report_id=found_report.id,
        claimant_id=admin_profile.id,
        status=ClaimStatus.PENDING,
    )

    # Create claim by student
    claim_student = Claim(
        report_id=found_report.id,
        claimant_id=student_profile.id,
        status=ClaimStatus.PENDING,
    )
    db.session.add_all([claim_admin, claim_student])
    db.session.commit()

    # Admin request with role=my-claims - should see own claims only
    rv = client.get("/api/v1/claims?role=my-claims",
        headers={"X-CSRF-Token": csrf_token})
    assert rv.status_code == 200
    data = rv.get_json()
    assert len(data["claims"]) == 1
    assert data["claims"][0]["claimant_id"] == admin_profile.id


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


# === Matches Endpoint Tests ===

def test_list_matches_requires_auth(app, db):
    """Test GET /matches requires authentication."""
    client = app.test_client()
    rv = client.get("/api/v1/matches")
    assert rv.status_code == 401


def test_list_matches_returns_empty_when_no_matches(app, db, create_demo_user, password):
    """Test GET /matches returns empty list when no matches exist."""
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

    rv = client.get("/api/v1/matches",
        headers={"X-CSRF-Token": csrf_token})
    assert rv.status_code == 200
    data = rv.get_json()
    assert data["matches"] == []
    assert data["total"] == 0
    assert data["page"] == 1
    assert data["per_page"] == 10
    assert data["total_pages"] == 0


def test_list_matches_returns_paginated_results(
    app, db, matching_config, create_demo_user, password
):
    """Test GET /matches returns paginated matches with proper structure."""
    client = app.test_client()
    profile, auth_user = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    # Create test category, building and location
    category = Category(name="Bicycle", slug="bicycle", is_active=True)
    building = Building(name="Main Building", code="MB")
    db.session.add(category)
    db.session.add(building)
    db.session.commit()

    location = Location(name="Library", building_id=building.id, floor="1st")
    db.session.add(location)
    db.session.commit()

    # Create a LOST report
    lost_report = Report(
        item_name="Red Bicycle",
        description="A red mountain bicycle",
        report_type="LOST",
        status=ReportStatus.ACTIVE,
        category_id=category.id,
        location_id=location.id,
        reporter_id=profile.id
    )
    db.session.add(lost_report)
    db.session.commit()

    # Create a FOUND report
    found_report = Report(
        item_name="Red Bicycle",
        description="A red mountain bicycle",
        report_type="FOUND",
        status=ReportStatus.ACTIVE,
        category_id=category.id,
        location_id=location.id,
        reporter_id=profile.id
    )
    db.session.add(found_report)
    db.session.commit()

    # Create a match
    config = MatchingConfigVersion.query.first()
    match = ReportMatch(
        lost_report_id=lost_report.id,
        found_report_id=found_report.id,
        total_score=95.5,
        score_name=0.9,
        score_description=0.9,
        config_version_id=config.id if config else None
    )
    db.session.add(match)
    db.session.commit()

    login_resp = client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    rv = client.get("/api/v1/matches",
        headers={"X-CSRF-Token": csrf_token})
    assert rv.status_code == 200
    data = rv.get_json()
    assert len(data["matches"]) == 1
    assert data["total"] == 1
    assert data["matches"][0]["score"] == 95.5
    assert data["matches"][0]["lost_report"]["title"] == "Red Bicycle"
    assert data["matches"][0]["found_report"]["title"] == "Red Bicycle"


def test_list_matches_supports_pagination_and_min_score(
    app, db, matching_config, create_demo_user, password, admin_user
):
    """Test GET /matches pagination and filtering by min_score."""
    client = app.test_client()
    admin_profile, admin_auth = admin_user

    login_resp = client.post("/api/v1/auth/login", json={
        "email": admin_profile.email,
        "password": ADMIN_TEST_PASSWORD
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Create test category, building and location
    category = Category(name="Bicycle", slug="bicycle", is_active=True)
    building = Building(name="Main Building", code="MB")
    db.session.add(category)
    db.session.add(building)
    db.session.commit()

    location = Location(name="Library", building_id=building.id, floor="1st")
    db.session.add(location)
    db.session.commit()

    # Create multiple matches with different scores
    for i in range(3):
        lost_report = Report(
            item_name=f"Bicycle {i}",
            description=f"A bicycle {i}",
            report_type="LOST",
            status=ReportStatus.ACTIVE,
            category_id=category.id,
            location_id=location.id,
            reporter_id=admin_profile.id
        )
        found_report = Report(
            item_name=f"Bicycle {i}",
            description=f"A bicycle {i}",
            report_type="FOUND",
            status=ReportStatus.ACTIVE,
            category_id=category.id,
            location_id=location.id,
            reporter_id=admin_profile.id
        )
        db.session.add_all([lost_report, found_report])
        db.session.commit()

        match = ReportMatch(
            lost_report_id=lost_report.id,
            found_report_id=found_report.id,
            total_score=40.0 + i * 10,  # 40, 50, 60
        )
        db.session.add(match)
        db.session.commit()

    # Test pagination
    rv = client.get("/api/v1/matches?page=1&per_page=2",
        headers={"X-CSRF-Token": csrf_token})
    assert rv.status_code == 200
    data = rv.get_json()
    assert len(data["matches"]) == 2
    assert data["page"] == 1
    assert data["per_page"] == 2
    assert data["total_pages"] == 2  # 3 items, 2 per page = 2 pages

    # Test min_score filter
    rv = client.get("/api/v1/matches?min_score=50",
        headers={"X-CSRF-Token": csrf_token})
    assert rv.status_code == 200
    data = rv.get_json()
    assert data["total"] == 2  # Only scores 50 and 60 >= 50


def test_create_claim_from_reported_status(
    app, client, db, create_demo_user, matching_config
):
    """Test user can create a claim on a newly created FOUND report with REPORTED status.

    This is the typical flow when a user creates a FOUND item - it starts with
    REPORTED status and should be claimable by others.
    """
    profile, auth_user = create_demo_user(
        role=UserRole.STUDENT,
        password="Password123!",
        usn=unique_usn()
    )

    # Create a FOUND report with REPORTED status (what happens when first created)
    found_report = Report(
        item_name="Black Wallet",
        description="Leather wallet with cards",
        report_type="FOUND",
        status=ReportStatus.REPORTED,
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
    # Verify report status was updated to CLAIM_REQUESTED
    updated_report = db.session.get(Report, found_report.id)
    assert updated_report.status == ReportStatus.CLAIM_REQUESTED
