"""End-to-end core workflow test: register → login → reports → matching → claim → approve → handover → confirm."""
from datetime import UTC, datetime

import pytest

from app.models.category import Category
from app.models.handover import Handover, HandoverStatus
from app.models.location import Building, Location
from app.models.matching import MatchingConfigVersion
from app.models.notification import Notification
from app.models.report import (
    Claim,
    ClaimStatus,
    Report,
    ReportStatus,
)
from app.models.user import UserRole
from tests.conftest import ADMIN_TEST_PASSWORD, unique_usn


@pytest.fixture
def password():
    return "Password123!"


@pytest.fixture
def matching_config(db):
    """Create a matching configuration for testing.

    Weights must sum to 100 as per the model requirement.
    """
    config = MatchingConfigVersion(
        version_name="v1.0",
        weight_name=25.0,
        weight_description=25.0,
        weight_category=15.0,
        weight_location=15.0,
        weight_color=10.0,
        weight_brand=10.0,
        threshold_auto_approve=85.0,
        threshold_review=70.0,
        threshold_hidden=40.0,
        is_active=True,
    )
    db.session.add(config)
    db.session.commit()
    return config


@pytest.fixture
def test_category(db):
    """Create a test category."""
    category = Category(name="Electronics", slug="electronics", is_active=True)
    db.session.add(category)
    db.session.commit()
    return category


@pytest.fixture
def test_location(db):
    """Create a test building and location."""
    building = Building(name="Main Building", code="MB")
    db.session.add(building)
    db.session.commit()

    location = Location(name="Library", building_id=building.id, floor="1st", is_active=True)
    db.session.add(location)
    db.session.commit()
    return location


def login_client(client, email, password):
    """Helper to log in and return CSRF token."""
    login_resp = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": password
    })
    assert login_resp.status_code == 200
    return login_resp.get_json().get("csrf_token")


def login_client_and_get_cookies(app, email, password):
    """Helper to log in using a fresh test client and return (csrf_token, client)."""
    client = app.test_client()
    login_resp = client.post("/api/v1/auth/login", json={
        "email": email,
        "password": password
    })
    assert login_resp.status_code == 200
    return login_resp.get_json().get("csrf_token"), client


def test_core_workflow_full_cycle(app, db, matching_config, test_category, test_location, create_demo_user, password):
    """
    End-to-end test covering the complete lost-and-found workflow:
    1. Student A registers
    2. Student B registers
    3. Student B creates a FOUND report
    4. Student A creates a LOST report
    5. Admin runs matching
    6. Student A claims the FOUND report
    7. Admin approves the claim
    8. Student A creates handover token
    9. Student A confirms handover
    10. Verify report status is RETURNED and notifications sent
    """
    # Create an admin user for the test
    admin_profile, admin_auth_user = create_demo_user(role=UserRole.ADMIN, password=ADMIN_TEST_PASSWORD)

    # Use separate test clients for each user to avoid session cookie conflicts
    # Register using a temporary client
    reg_client = app.test_client()
    app.config["ALLOW_DIRECT_REGISTRATION"] = True

    # === Step 1: Register Student A ===
    student_a_usn = unique_usn()
    student_a_email = f"student_a_{student_a_usn}@example.com"
    register_resp_a = reg_client.post("/api/v1/auth/register", json={
        "usn": student_a_usn,
        "display_name": "Student A",
        "email": student_a_email,
        "password": password,
        "password_confirm": password,
    })
    assert register_resp_a.status_code == 201, f"Student A registration failed: {register_resp_a.get_json()}"
    data_a = register_resp_a.get_json()
    assert data_a["message"] == "Account created successfully"

    # === Step 2: Register Student B ===
    student_b_usn = unique_usn()
    student_b_email = f"student_b_{student_b_usn}@example.com"
    register_resp_b = reg_client.post("/api/v1/auth/register", json={
        "usn": student_b_usn,
        "display_name": "Student B",
        "email": student_b_email,
        "password": password,
        "password_confirm": password,
    })
    assert register_resp_b.status_code == 201, f"Student B registration failed: {register_resp_b.get_json()}"
    data_b = register_resp_b.get_json()
    assert data_b["message"] == "Account created successfully"

    # === Step 3: Login both students using separate clients ===
    csrf_a, client_a = login_client_and_get_cookies(app, student_a_email, password)
    csrf_b, client_b = login_client_and_get_cookies(app, student_b_email, password)

    # === Step 4: Student B creates a FOUND report ===
    found_report_data = {
        "report_type": "FOUND",
        "category_id": test_category.id,
        "location_id": test_location.id,
        "item_name": "Black iPhone 15 Pro",
        "description": "Found a black iPhone 15 Pro with a cracked screen protector",
        "color": "Black",
        "brand": "Apple",
        "serial_number": "ABC123XYZ",
        "incident_date": datetime.now(UTC).isoformat(),
    }
    found_resp = client_b.post(
        "/api/v1/reports",
        json=found_report_data,
        headers={"X-CSRF-Token": csrf_b}
    )
    assert found_resp.status_code == 201, f"Found report creation failed: {found_resp.get_json()}"
    found_report = found_resp.get_json()["report"]
    found_report_id = found_report["id"]
    assert found_report["report_type"] == "FOUND"
    assert found_report["status"] == "REPORTED"

    # Student B activates the report (changes status from REPORTED to ACTIVE)
    activate_resp = client_b.post(
        f"/api/v1/reports/{found_report_id}/status",
        json={"status": "ACTIVE", "reason": "Activating found item"},
        headers={"X-CSRF-Token": csrf_b}
    )
    assert activate_resp.status_code == 200
    assert activate_resp.get_json()["report"]["status"] == "ACTIVE"

    # === Step 5: Student A creates a LOST report ===
    lost_report_data = {
        "report_type": "LOST",
        "category_id": test_category.id,
        "location_id": test_location.id,
        "item_name": "Black iPhone 15 Pro",
        "description": "Lost my black iPhone 15 Pro with a cracked screen protector",
        "color": "Black",
        "brand": "Apple",
        "serial_number": "ABC123XYZ",
        "incident_date": datetime.now(UTC).isoformat(),
    }
    lost_resp = client_a.post(
        "/api/v1/reports",
        json=lost_report_data,
        headers={"X-CSRF-Token": csrf_a}
    )
    assert lost_resp.status_code == 201, f"Lost report creation failed: {lost_resp.get_json()}"
    lost_report = lost_resp.get_json()["report"]
    lost_report_id = lost_report["id"]
    assert lost_report["report_type"] == "LOST"
    assert lost_report["status"] == "REPORTED"

    # Student A activates the LOST report
    activate_lost_resp = client_a.post(
        f"/api/v1/reports/{lost_report_id}/status",
        json={"status": "ACTIVE", "reason": "Activating lost item"},
        headers={"X-CSRF-Token": csrf_a}
    )
    assert activate_lost_resp.status_code == 200
    assert activate_lost_resp.get_json()["report"]["status"] == "ACTIVE"

    # === Step 6: Admin runs matching for the FOUND report ===
    csrf_admin, client_admin = login_client_and_get_cookies(app, admin_profile.email, ADMIN_TEST_PASSWORD)

    match_resp = client_admin.post(
        f"/api/v1/matching/run/{found_report_id}",
        headers={"X-CSRF-Token": csrf_admin}
    )
    assert match_resp.status_code == 200, f"Matching failed: {match_resp.get_json()}"
    match_data = match_resp.get_json()
    assert match_data["found_report_id"] == found_report_id
    assert match_data["matches_count"] >= 1
    match = match_data["matches"][0]
    assert match["lost_report_id"] == lost_report_id
    assert match["total_score"] > 70  # Should be high match due to identical details

    # === Step 7: Student A creates a claim on the FOUND report ===
    claim_resp = client_a.post(
        "/api/v1/claims",
        json={
            "report_id": found_report_id,
            "claim_note": "This is my phone - I can unlock it with Face ID",
            "ownership_verification_answer": "Unlock with Face ID"
        },
        headers={"X-CSRF-Token": csrf_a}
    )
    assert claim_resp.status_code == 201, f"Claim creation failed: {claim_resp.get_json()}"
    claim_data = claim_resp.get_json()
    claim_id = claim_data["claim"]["id"]
    assert claim_data["claim"]["status"] == "PENDING"
    # claimant should be Student A (the one making the claim)
    # Verify the FOUND report status changed to CLAIM_REQUESTED
    updated_found = client_b.get(
        f"/api/v1/reports/{found_report_id}",
        headers={"X-CSRF-Token": csrf_b}
    ).get_json()["report"]
    assert updated_found["status"] == "CLAIM_REQUESTED"

    # === Step 8: Admin approves the claim ===
    approve_resp = client_admin.patch(
        f"/api/v1/claims/{claim_id}",
        json={"status": "APPROVED", "reviewer_note": "Claim verified - serial number matches"},
        headers={"X-CSRF-Token": csrf_admin}
    )
    assert approve_resp.status_code == 200, f"Claim approval failed: {approve_resp.get_json()}"
    approve_data = approve_resp.get_json()
    assert approve_data["claim"]["status"] == "APPROVED"
    assert approve_data["claim"]["handover_at"] is not None
    assert approve_data["claim"]["reviewer_id"] is not None

    # Verify FOUND report status changed to APPROVED
    approved_found = client_b.get(
        f"/api/v1/reports/{found_report_id}",
        headers={"X-CSRF-Token": csrf_b}
    ).get_json()["report"]
    assert approved_found["status"] == "APPROVED"

    # === Step 9: Student A creates handover token ===
    handover_resp = client_a.post(
        f"/api/v1/claims/{claim_id}/handover",
        headers={"X-CSRF-Token": csrf_a}
    )
    assert handover_resp.status_code == 201, f"Handover creation failed: {handover_resp.get_json()}"
    handover_data = handover_resp.get_json()
    token = handover_data["token"]
    assert handover_data["message"] == "Handover token generated"
    assert token is not None
    assert len(token) > 0
    assert handover_data["expires_at"] is not None

    # Verify handover record exists
    handover_record = Handover.query.filter_by(claim_id=claim_id).first()
    assert handover_record is not None
    assert handover_record.status == HandoverStatus.PENDING
    assert handover_record.token_hash == Handover.hash_token(token)

    # === Step 10: Student A confirms handover using the token ===
    confirm_resp = client_a.post(
        "/api/v1/handover/confirm",
        json={"token": token},
        headers={"X-CSRF-Token": csrf_a}
    )
    assert confirm_resp.status_code == 200, f"Handover confirmation failed: {confirm_resp.get_json()}"
    confirm_data = confirm_resp.get_json()
    assert confirm_data["message"] == "Handover confirmed successfully"

    # === Step 11: Verify final state ===
    # 1. Claim should have handover_at set
    claim = Claim.query.get(claim_id)
    assert claim.status == ClaimStatus.APPROVED
    assert claim.handover_at is not None

    # 2. FOUND report should be RETURNED
    final_found = Report.query.get(found_report_id)
    assert final_found.status == ReportStatus.RETURNED

    # 3. LOST report should be RETURNED
    final_lost = Report.query.get(lost_report_id)
    assert final_lost.status == ReportStatus.RETURNED

    # 4. Handover record should be CONFIRMED
    handover_record = Handover.query.filter_by(claim_id=claim_id).first()
    assert handover_record.status == HandoverStatus.CONFIRMED
    assert handover_record.confirmed_at is not None
    assert handover_record.confirmed_by_id == claim.claimant_id

    # 5. Notifications should exist for both parties
    # Student A (claimant) should have handover confirmed notification
    notifications_a = Notification.query.filter_by(user_id=claim.claimant_id).all()
    handover_notifs_a = [n for n in notifications_a if n.type.value == "HANDOVER_CONFIRMED"]
    assert len(handover_notifs_a) >= 1, f"Expected HANDOVER_CONFIRMED notification for claimant, got: {[n.type.value for n in notifications_a]}"

    # Student B (finder/reporter) should have handover confirmed notification
    notifications_b = Notification.query.filter_by(user_id=final_found.reporter_id).all()
    handover_notifs_b = [n for n in notifications_b if n.type.value == "HANDOVER_CONFIRMED"]
    assert len(handover_notifs_b) >= 1, f"Expected HANDOVER_CONFIRMED notification for finder, got: {[n.type.value for n in notifications_b]}"

    # 6. Claim submitted notification should exist for Student B
    claim_notifs_b = [n for n in notifications_b if n.type.value == "CLAIM_SUBMITTED"]
    assert len(claim_notifs_b) >= 1

    # 7. Claim approved notification should exist for Student A
    approved_notifs_a = [n for n in notifications_a if n.type.value == "CLAIM_APPROVED"]
    assert len(approved_notifs_a) >= 1

    # === Verify audit logs exist for key actions ===
    from app.models.audit import AuditLog

    # Report creation audit logs
    audit_found_create = AuditLog.query.filter_by(
        action="report_create",
        resource_id=found_report_id
    ).first()
    assert audit_found_create is not None

    audit_lost_create = AuditLog.query.filter_by(
        action="report_create",
        resource_id=lost_report_id
    ).first()
    assert audit_lost_create is not None

    # Claim creation audit log
    audit_claim_create = AuditLog.query.filter_by(
        action="claim_create",
        resource_id=claim_id
    ).first()
    assert audit_claim_create is not None

    # Claim approval audit log
    audit_claim_approve = AuditLog.query.filter_by(
        action="claim_approve",
        resource_id=claim_id
    ).first()
    assert audit_claim_approve is not None

    # Handover confirmation audit log
    audit_handover = AuditLog.query.filter_by(
        action="handover_confirm",
        resource_id=claim_id
    ).first()
    assert audit_handover is not None


def test_core_workflow_claim_withdrawal(app, db, matching_config, test_category, test_location, create_demo_user, password):
    """Test that a claimant can withdraw their own pending claim."""
    reg_client = app.test_client()
    app.config["ALLOW_DIRECT_REGISTRATION"] = True

    # Register Student A
    student_a_usn = unique_usn()
    student_a_email = f"studenta_{student_a_usn}@example.com"
    reg_client.post("/api/v1/auth/register", json={
        "usn": student_a_usn, "display_name": "Student A", "email": student_a_email,
        "password": password, "password_confirm": password,
    })

    # Register Student B
    student_b_usn = unique_usn()
    student_b_email = f"studentb_{student_b_usn}@example.com"
    reg_client.post("/api/v1/auth/register", json={
        "usn": student_b_usn, "display_name": "Student B", "email": student_b_email,
        "password": password, "password_confirm": password,
    })

    # Login both students using separate clients
    csrf_a, client_a = login_client_and_get_cookies(app, student_a_email, password)
    csrf_b, client_b = login_client_and_get_cookies(app, student_b_email, password)

    # Student B creates FOUND report
    found_resp = client_b.post("/api/v1/reports", json={
        "report_type": "FOUND", "category_id": test_category.id, "location_id": test_location.id,
        "item_name": "Blue Backpack", "description": "Canvas backpack",
        "color": "Blue", "brand": "NorthFace"
    }, headers={"X-CSRF-Token": csrf_b})
    found_report_id = found_resp.get_json()["report"]["id"]

    # Activate it
    client_b.post(f"/api/v1/reports/{found_report_id}/status", json={"status": "ACTIVE"},
                headers={"X-CSRF-Token": csrf_b})

    # Student A creates claim
    claim_resp = client_a.post("/api/v1/claims", json={
        "report_id": found_report_id, "claim_note": "This is mine"
    }, headers={"X-CSRF-Token": csrf_a})
    claim_id = claim_resp.get_json()["claim"]["id"]

    # Student A withdraws the claim
    withdraw_resp = client_a.patch(
        f"/api/v1/claims/{claim_id}",
        json={"status": "WITHDRAWN"},
        headers={"X-CSRF-Token": csrf_a}
    )
    assert withdraw_resp.status_code == 200
    assert withdraw_resp.get_json()["claim"]["status"] == "WITHDRAWN"

    # Verify report status reverted to ACTIVE (owner can change status)
    report = client_b.get(f"/api/v1/reports/{found_report_id}", headers={"X-CSRF-Token": csrf_b}).get_json()["report"]
    assert report["status"] == "ACTIVE"


def test_core_workflow_duplicate_claim_rejected(app, db, matching_config, test_category, test_location, create_demo_user, password):
    """Test that duplicate claims on the same report are rejected."""
    reg_client = app.test_client()
    app.config["ALLOW_DIRECT_REGISTRATION"] = True

    # Register Student A
    student_a_usn = unique_usn()
    student_a_email = f"studenta_{student_a_usn}@example.com"
    reg_client.post("/api/v1/auth/register", json={
        "usn": student_a_usn, "display_name": "Student A", "email": student_a_email,
        "password": password, "password_confirm": password,
    })

    # Register Student B
    student_b_usn = unique_usn()
    student_b_email = f"studentb_{student_b_usn}@example.com"
    reg_client.post("/api/v1/auth/register", json={
        "usn": student_b_usn, "display_name": "Student B", "email": student_b_email,
        "password": password, "password_confirm": password,
    })

    # Login both students using separate clients
    csrf_a, client_a = login_client_and_get_cookies(app, student_a_email, password)
    csrf_b, client_b = login_client_and_get_cookies(app, student_b_email, password)

    # Student B creates FOUND report
    found_resp = client_b.post("/api/v1/reports", json={
        "report_type": "FOUND", "category_id": test_category.id, "location_id": test_location.id,
        "item_name": "Red Wallet", "description": "Leather wallet",
        "color": "Red", "brand": "Coach"
    }, headers={"X-CSRF-Token": csrf_b})
    found_report_id = found_resp.get_json()["report"]["id"]

    client_b.post(f"/api/v1/reports/{found_report_id}/status", json={"status": "ACTIVE"},
                headers={"X-CSRF-Token": csrf_b})

    # Student A creates first claim
    claim1_resp = client_a.post("/api/v1/claims", json={
        "report_id": found_report_id, "claim_note": "First claim"
    }, headers={"X-CSRF-Token": csrf_a})
    assert claim1_resp.status_code == 201

    # Student A tries to create duplicate claim
    claim2_resp = client_a.post("/api/v1/claims", json={
        "report_id": found_report_id, "claim_note": "Second claim"
    }, headers={"X-CSRF-Token": csrf_a})
    assert claim2_resp.status_code == 400
    assert "already have a claim" in claim2_resp.get_json()["message"].lower()


def test_core_workflow_matching_requires_admin(app, db, matching_config, test_category, test_location, create_demo_user, password):
    """Test that matching endpoint requires ADMIN or STAFF role."""
    reg_client = app.test_client()
    app.config["ALLOW_DIRECT_REGISTRATION"] = True

    # Register Student A
    student_a_usn = unique_usn()
    student_a_email = f"studenta_{student_a_usn}@example.com"
    reg_client.post("/api/v1/auth/register", json={
        "usn": student_a_usn, "display_name": "Student A", "email": student_a_email,
        "password": password, "password_confirm": password,
    })

    # Register Student B
    student_b_usn = unique_usn()
    student_b_email = f"studentb_{student_b_usn}@example.com"
    reg_client.post("/api/v1/auth/register", json={
        "usn": student_b_usn, "display_name": "Student B", "email": student_b_email,
        "password": password, "password_confirm": password,
    })

    # Login both students using separate clients
    csrf_a, client_a = login_client_and_get_cookies(app, student_a_email, password)
    csrf_b, client_b = login_client_and_get_cookies(app, student_b_email, password)

    # Student B creates FOUND report
    found_resp = client_b.post("/api/v1/reports", json={
        "report_type": "FOUND", "category_id": test_category.id, "location_id": test_location.id,
        "item_name": "Green Bottle", "description": "Water bottle",
        "color": "Green", "brand": "Nalgene"
    }, headers={"X-CSRF-Token": csrf_b})
    found_report_id = found_resp.get_json()["report"]["id"]

    # Student A tries to run matching (should fail with 403)
    match_resp = client_a.post(
        f"/api/v1/matching/run/{found_report_id}",
        headers={"X-CSRF-Token": csrf_a}
    )
    assert match_resp.status_code == 403
    assert "not authorized" in match_resp.get_json()["message"].lower()


def test_core_workflow_invalid_status_transitions(app, db, test_category, test_location, create_demo_user, password):
    """Test that invalid status transitions are rejected."""
    reg_client = app.test_client()
    app.config["ALLOW_DIRECT_REGISTRATION"] = True

    # Register Student A
    student_a_usn = unique_usn()
    student_a_email = f"studenta_{student_a_usn}@example.com"
    reg_client.post("/api/v1/auth/register", json={
        "usn": student_a_usn, "display_name": "Student A", "email": student_a_email,
        "password": password, "password_confirm": password,
    })

    # Login Student A using separate client
    csrf_a, client_a = login_client_and_get_cookies(app, student_a_email, password)

    # Create LOST report
    lost_resp = client_a.post("/api/v1/reports", json={
        "report_type": "LOST", "category_id": test_category.id, "location_id": test_location.id,
        "item_name": "Yellow Umbrella", "description": "Compact umbrella",
        "color": "Yellow", "brand": "Totes"
    }, headers={"X-CSRF-Token": csrf_a})
    lost_report_id = lost_resp.get_json()["report"]["id"]

    # Try invalid transition: REPORTED -> RETURNED (not allowed)
    invalid_resp = client_a.post(
        f"/api/v1/reports/{lost_report_id}/status",
        json={"status": "RETURNED"},
        headers={"X-CSRF-Token": csrf_a}
    )
    assert invalid_resp.status_code == 400
    assert "invalid status transition" in invalid_resp.get_json()["message"].lower()

    # Valid transition: REPORTED -> ACTIVE
    valid_resp = client_a.post(
        f"/api/v1/reports/{lost_report_id}/status",
        json={"status": "ACTIVE"},
        headers={"X-CSRF-Token": csrf_a}
    )
    assert valid_resp.status_code == 200
    assert valid_resp.get_json()["report"]["status"] == "ACTIVE"
