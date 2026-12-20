"""
tests/test_reports.py
Tests for reports API endpoints.
"""

import pytest
from app.models.report import Report, ReportStatus, ReportType
from app.models.category import Category
from app.models.user import UserRole
from app.models.audit import AuditLog
from tests.conftest import ADMIN_TEST_PASSWORD, unique_usn


@pytest.fixture
def password():
    """Test password for demo users."""
    return "Password123!"


@pytest.fixture
def create_test_report(db, create_demo_user, password):
    """Factory to create a test report with a user who owns it."""
    def _create_report(**kwargs):
        user_kwargs = kwargs.pop("user_kwargs", {})
        report_kwargs = kwargs.pop("report_kwargs", {})

        # Ensure password and usn are set
        user_kwargs.setdefault("password", password)
        user_kwargs.setdefault("usn", unique_usn())

        profile, auth_user = create_demo_user(**user_kwargs)

        report = Report(
            report_type=report_kwargs.get("report_type", ReportType.LOST),
            reporter_id=profile.id,
            category_id=report_kwargs.get("category_id"),
            location_id=report_kwargs.get("location_id"),
            item_name=report_kwargs.get("item_name", "Test Item"),
            description=report_kwargs.get("description", "Test description"),
            color=report_kwargs.get("color"),
            brand=report_kwargs.get("brand"),
            serial_number=report_kwargs.get("serial_number"),
            status=ReportStatus.REPORTED,
        )
        db.session.add(report)
        db.session.commit()

        return report, profile, auth_user

    return _create_report


# === Authentication Tests ===

def test_list_reports_requires_auth(app):
    """Test that listing reports requires authentication (401)."""
    client = app.test_client()
    response = client.get("/api/v1/reports")
    assert response.status_code == 401


def test_get_report_requires_auth(app):
    """Test that getting a single report requires authentication (401)."""
    client = app.test_client()
    response = client.get("/api/v1/reports/1")
    assert response.status_code == 401


def test_create_report_requires_auth(app):
    """Test that creating a report requires authentication (401)."""
    client = app.test_client()
    response = client.post("/api/v1/reports", json={
        "report_type": "LOST",
        "item_name": "Test Item"
    })
    assert response.status_code == 401


def test_update_report_status_requires_auth(app):
    """Test that updating report status requires authentication (401)."""
    client = app.test_client()
    response = client.post("/api/v1/reports/1/status", json={
        "status": "ACTIVE"
    })
    assert response.status_code == 401


# === Private Details Visibility Tests ===

def test_non_owner_cannot_see_private_details(app, db, create_test_report, create_demo_user, password):
    """Test that non-owners cannot see private details in list/get responses."""
    from app.models.report import ReportPrivateDetails

    # Create a report with private details owned by one user
    report1, owner1, _ = create_test_report()
    private = ReportPrivateDetails(
        report_id=report1.id,
        identifying_marks="scar on left hand",
        secret_detail="my secret info",
        contact_preference="email"
    )
    db.session.add(private)
    db.session.commit()

    # Use a separate client for non-owner to avoid session leakage
    client = app.test_client()

    # Create another user who is NOT the owner - receive create_demo_user as fixture
    profile2, auth_user2 = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    # Login as the non-owner and get CSRF token
    login_resp = client.post("/api/v1/auth/login", json={
        "email": profile2.email,
        "password": password
    })

    # Get the report
    response = client.get(f"/api/v1/reports/{report1.id}")
    data = response.get_json()

    assert response.status_code == 200
    # Should not have private_details in response
    assert "private_details" not in data.get("report", {})


def test_owner_can_see_private_details(app, db, create_test_report):
    """Test that report owner CAN see private details in get response."""
    from app.models.report import ReportPrivateDetails

    # Create a report with private details
    report, owner, _ = create_test_report()
    private = ReportPrivateDetails(
        report_id=report.id,
        identifying_marks="scar on left hand",
        secret_detail="my secret info",
        contact_preference="email"
    )
    db.session.add(private)
    db.session.commit()

    # Use separate client for owner
    client = app.test_client()

    # Login as the owner
    client.post("/api/v1/auth/login", json={
        "email": owner.email,
        "password": "Password123!"
    })

    # Get the report
    response = client.get(f"/api/v1/reports/{report.id}")
    data = response.get_json()

    assert response.status_code == 200
    assert "private_details" in data.get("report", {})
    assert data["report"]["private_details"]["identifying_marks"] == "scar on left hand"
    assert data["report"]["private_details"]["secret_detail"] == "my secret info"


def test_admin_can_always_see_private_details(app, db, create_test_report, admin_user):
    """Test that admin can always see private details."""
    from app.models.report import ReportPrivateDetails

    client = app.test_client()
    admin_profile, admin_auth = admin_user

    # Create a report with private details owned by someone else
    report, owner, _ = create_test_report()
    private = ReportPrivateDetails(
        report_id=report.id,
        identifying_marks="scar on wrist",
        secret_detail="owner's secret",
        contact_preference="phone"
    )
    db.session.add(private)
    db.session.commit()

    # Login as ADMIN
    client.post("/api/v1/auth/login", json={
        "email": admin_profile.email,
        "password": ADMIN_TEST_PASSWORD
    })

    # Get the report
    response = client.get(f"/api/v1/reports/{report.id}")
    data = response.get_json()

    assert response.status_code == 200
    assert "private_details" in data.get("report", {})
    assert data["report"]["private_details"]["secret_detail"] == "owner's secret"


# === Status Transition Tests ===

def test_invalid_status_transition_returns_400(app, db, create_test_report, create_demo_user, password):
    """Test that invalid status transitions return 400 with proper error message."""
    # Create a report and login as owner
    report, owner, _ = create_test_report()

    # Use separate client
    client = app.test_client()
    login_resp = client.post("/api/v1/auth/login", json={
        "email": owner.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Try invalid transition: REPORTED -> APPROVED (should go through others first)
    response = client.post(f"/api/v1/reports/{report.id}/status", json={
        "status": "APPROVED"
    }, headers={"X-CSRF-Token": csrf_token})

    assert response.status_code == 400
    data = response.get_json()
    assert "Invalid status transition" in data["message"]
    assert "REPORTED" in data["message"]
    assert "APPROVED" in data["message"]


def test_valid_status_transition_succeeds(app, db, create_test_report, create_demo_user, password):
    """Test that valid status transitions succeed."""
    # Create a report and login as owner
    report, owner, _ = create_test_report()

    # Use separate client
    client = app.test_client()
    login_resp = client.post("/api/v1/auth/login", json={
        "email": owner.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Valid transition: REPORTED -> ACTIVE
    response = client.post(f"/api/v1/reports/{report.id}/status", json={
        "status": "ACTIVE"
    }, headers={"X-CSRF-Token": csrf_token})

    assert response.status_code == 200
    data = response.get_json()
    assert data["report"]["status"] == "ACTIVE"


def test_same_status_returns_400(app, db, create_test_report, create_demo_user, password):
    """Test that setting same status returns 400."""
    report, owner, _ = create_test_report()

    # Use separate client
    client = app.test_client()
    login_resp = client.post("/api/v1/auth/login", json={
        "email": owner.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    response = client.post(f"/api/v1/reports/{report.id}/status", json={
        "status": "REPORTED"
    }, headers={"X-CSRF-Token": csrf_token})

    assert response.status_code == 400
    assert "already has this status" in response.get_json()["message"]


def test_valid_status_chain_works(app, db, create_test_report, create_demo_user, password):
    """Test that a chain of valid transitions works correctly."""
    report, owner, _ = create_test_report()

    # Use separate client
    client = app.test_client()
    login_resp = client.post("/api/v1/auth/login", json={
        "email": owner.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # REPORTED -> ACTIVE -> CLAIM_REQUESTED -> UNDER_VERIFICATION -> APPROVED
    transitions = ["ACTIVE", "CLAIM_REQUESTED", "UNDER_VERIFICATION", "APPROVED"]

    for status in transitions:
        response = client.post(f"/api/v1/reports/{report.id}/status", json={
            "status": status
        }, headers={"X-CSRF-Token": csrf_token})
        assert response.status_code == 200, f"Failed at {status}: {response.get_json()}"

    # Verify final status
    response = client.get(f"/api/v1/reports/{report.id}")
    assert response.get_json()["report"]["status"] == "APPROVED"


# === History Row Creation Tests ===

def test_status_change_creates_history_row(app, db, create_test_report, create_demo_user, password):
    """Test that status change creates a ReportStatusHistory entry."""
    report, owner, _ = create_test_report()

    # Use separate client
    client = app.test_client()
    login_resp = client.post("/api/v1/auth/login", json={
        "email": owner.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Change status
    response = client.post(f"/api/v1/reports/{report.id}/status", json={
        "status": "ACTIVE"
    }, headers={"X-CSRF-Token": csrf_token})
    assert response.status_code == 200

    db.session.refresh(report)
    # Check history was created
    assert len(report.status_history) >= 1

    history = report.status_history[-1]
    assert history.from_status == "REPORTED"
    assert history.to_status == "ACTIVE"
    assert history.changed_by_id == owner.id


def test_history_contains_reason(app, db, create_test_report, create_demo_user, password):
    """Test that status history includes the reason if provided."""
    report, owner, _ = create_test_report()

    # Use separate client
    client = app.test_client()
    login_resp = client.post("/api/v1/auth/login", json={
        "email": owner.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    response = client.post(f"/api/v1/reports/{report.id}/status", json={
        "status": "ACTIVE",
        "reason": "User found their item"
    }, headers={"X-CSRF-Token": csrf_token})
    assert response.status_code == 200

    db.session.refresh(report)
    history = report.status_history[-1]
    assert history.reason == "User found their item"


# === Pagination Tests ===

def test_page_size_default(app, db, create_test_report, create_demo_user, password):
    """Test that default page size is 20."""
    # Create a user and login
    profile, auth_user = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    # Create multiple reports owned by this user
    for i in range(30):
        report = Report(
            report_type=ReportType.LOST,
            reporter_id=profile.id,
            item_name=f"Item {i}",
            description="Test description",
            status=ReportStatus.REPORTED,
        )
        db.session.add(report)
    db.session.commit()

    # Use separate client
    client = app.test_client()
    client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })

    response = client.get("/api/v1/reports")
    data = response.get_json()

    assert data["pagination"]["per_page"] == 20


def test_page_size_cap_at_50(app, db, create_test_report, create_demo_user, password):
    """Test that page_size is capped at 50."""
    report, owner, _ = create_test_report()

    # Use separate client
    client = app.test_client()
    client.post("/api/v1/auth/login", json={
        "email": owner.email,
        "password": password
    })

    # Try to request 100 items per page
    response = client.get("/api/v1/reports?per_page=100")
    data = response.get_json()

    # Should be capped at 50
    assert data["pagination"]["per_page"] == 50


def test_page_size_exceeded_still_returns_50(app, db, create_test_report, create_demo_user, password):
    """Test that requesting more than 50 items returns exactly 50."""
    report, owner, _ = create_test_report()

    # Use separate client
    client = app.test_client()
    client.post("/api/v1/auth/login", json={
        "email": owner.email,
        "password": password
    })

    # Request with per_page=500
    response = client.get("/api/v1/reports?per_page=500")
    data = response.get_json()

    # Pagination should show exactly 50
    assert data["pagination"]["per_page"] == 50


# === Filter Tests ===

def test_filter_by_report_type(app, db, create_test_report, create_demo_user, password):
    """Test filtering reports by type (LOST/FOUND)."""
    from app.models.report import Report as ReportModel

    # Create user
    profile, auth_user = create_demo_user(
        email="filter_type_user@kit.edu.in",
        password=password,
        usn=unique_usn(),
        role=UserRole.STUDENT
    )

    # Create LOST report
    report_lost = ReportModel(
        report_type=ReportType.LOST,
        reporter_id=profile.id,
        item_name="Lost Item",
        description="Test description",
        status=ReportStatus.REPORTED,
    )

    # Create FOUND report
    report_found = ReportModel(
        report_type=ReportType.FOUND,
        reporter_id=profile.id,
        item_name="Found Item",
        description="Test description",
        status=ReportStatus.REPORTED,
    )

    db.session.add_all([report_lost, report_found])
    db.session.commit()

    # Use separate client
    client = app.test_client()
    client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })

    # Filter for LOST
    response = client.get("/api/v1/reports?report_type=LOST")
    data = response.get_json()

    assert response.status_code == 200
    # Check that our report is in the results
    report_ids = [r["id"] for r in data["reports"]]
    assert report_lost.id in report_ids


def test_filter_by_status(app, db, create_test_report, create_demo_user, password):
    """Test filtering reports by status."""
    # Create user and report
    profile, auth_user = create_demo_user(
        email="filter_status_user@kit.edu.in",
        password=password,
        usn=unique_usn(),
        role=UserRole.STUDENT
    )

    report = Report(
        report_type=ReportType.LOST,
        reporter_id=profile.id,
        item_name="Test Item",
        description="Test description",
        status=ReportStatus.REPORTED,
    )
    db.session.add(report)
    db.session.commit()

    # Use separate client
    client = app.test_client()
    login_resp = client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Change status to ACTIVE
    client.post(f"/api/v1/reports/{report.id}/status", json={"status": "ACTIVE"}, headers={"X-CSRF-Token": csrf_token})

    # Filter for ACTIVE
    response = client.get("/api/v1/reports?status=ACTIVE")
    data = response.get_json()

    assert response.status_code == 200
    assert data["pagination"]["total_items"] >= 1


def test_filter_by_search(app, db, create_test_report, create_demo_user, password):
    """Test filtering reports by search term."""
    # Create user and report
    profile, auth_user = create_demo_user(
        email="filter_search_user@kit.edu.in",
        password=password,
        usn=unique_usn(),
        role=UserRole.STUDENT
    )

    report = Report(
        report_type=ReportType.LOST,
        reporter_id=profile.id,
        item_name="UniqueItemName123",
        description="Test description",
        status=ReportStatus.REPORTED,
    )
    db.session.add(report)
    db.session.commit()

    # Use separate client
    client = app.test_client()
    client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })

    response = client.get("/api/v1/reports?search=UniqueItemName")
    data = response.get_json()

    assert response.status_code == 200
    assert len(data["reports"]) >= 1
    # Verify the search result contains our item
    found = any("UniqueItemName" in r.get("item_name", "") for r in data["reports"])
    assert found


def test_filter_by_category(app, db, create_test_report, create_demo_user, password):
    """Test filtering reports by category_id."""
    # Create categories
    cat1 = Category(name="Electronics", slug="electronics", is_active=True)
    cat2 = Category(name="Books", slug="books", is_active=True)
    db.session.add_all([cat1, cat2])
    db.session.commit()

    # Create user
    profile, auth_user = create_demo_user(
        email="filter_category_user@kit.edu.in",
        password=password,
        usn=unique_usn(),
        role=UserRole.STUDENT
    )

    # Create reports in different categories
    report1 = Report(
        report_type=ReportType.LOST,
        reporter_id=profile.id,
        item_name="Item 1",
        description="Test description",
        category_id=cat1.id,
        status=ReportStatus.REPORTED,
    )
    report2 = Report(
        report_type=ReportType.LOST,
        reporter_id=profile.id,
        item_name="Item 2",
        description="Test description",
        category_id=cat2.id,
        status=ReportStatus.REPORTED,
    )

    db.session.add_all([report1, report2])
    db.session.commit()

    # Use separate client
    client = app.test_client()
    client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })

    response = client.get(f"/api/v1/reports?category_id={cat1.id}")
    data = response.get_json()

    assert response.status_code == 200


# === List Reports Tests ===

def test_list_reports_pagination(app, db, create_test_report, create_demo_user, password):
    """Test pagination metadata in list reports response."""
    # Create user
    profile, auth_user = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    # Create 5 reports
    for i in range(5):
        report = Report(
            report_type=ReportType.LOST,
            reporter_id=profile.id,
            item_name=f"Item {i}",
            description="Test description",
            status=ReportStatus.REPORTED,
        )
        db.session.add(report)
    db.session.commit()

    # Use separate client
    client = app.test_client()
    client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })

    response = client.get("/api/v1/reports?page=1&per_page=2")
    data = response.get_json()

    assert response.status_code == 200
    assert data["pagination"]["page"] == 1
    assert data["pagination"]["per_page"] == 2
    assert data["pagination"]["total_items"] >= 5
    assert data["pagination"]["total_pages"] >= 2


def test_list_reports_sorting(app, db, create_test_report, create_demo_user, password):
    """Test that sorting parameters work correctly."""
    # Create reports with different names
    report1 = Report(
        report_type=ReportType.LOST,
        reporter_id=1,
        item_name="Zebra Item",
        description="Test description",
        status=ReportStatus.REPORTED,
    )
    report2 = Report(
        report_type=ReportType.LOST,
        reporter_id=1,
        item_name="Alpha Item",
        description="Test description",
        status=ReportStatus.REPORTED,
    )

    db.session.add_all([report1, report2])
    db.session.commit()

    # Create user
    profile, auth_user = create_demo_user(
        email="sorting_user@kit.edu.in",
        password=password,
        usn=unique_usn(),
        role=UserRole.STUDENT
    )

    # Use separate client
    client = app.test_client()
    client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })

    # Sort ascending by item_name - should start with Alpha
    response = client.get("/api/v1/reports?sort=item_name&order=asc")
    data = response.get_json()

    assert response.status_code == 200
    if len(data["reports"]) > 0:
        assert data["reports"][0]["item_name"] == "Alpha Item"


def test_list_reports_includes_images(app, db, create_test_report, create_demo_user, password):
    """Test that list reports includes image data for reports with images."""
    from app.models.report import ReportImage

    # Create user and report
    profile, auth_user = create_demo_user(
        email="images_user@kit.edu.in",
        password=password,
        usn=unique_usn(),
        role=UserRole.STUDENT
    )

    report = Report(
        report_type=ReportType.LOST,
        reporter_id=profile.id,
        item_name="Test Item",
        description="Test description",
        status=ReportStatus.REPORTED,
    )
    db.session.add(report)
    db.session.flush()

    # Add an image
    img = ReportImage(
        report_id=report.id,
        file_path="/uploads/item.jpg",
        file_name="item.jpg",
        mime_type="image/jpeg",
        file_size=12345,
        is_primary=True,
        display_order=0
    )
    db.session.add(img)
    db.session.commit()

    # Use separate client
    client = app.test_client()
    client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })

    response = client.get(f"/api/v1/reports/{report.id}")
    data = response.get_json()

    assert response.status_code == 200
    assert "images" in data["report"]
    assert len(data["report"]["images"]) == 1


def test_list_reports_includes_category(app, db, create_test_report, create_demo_user, password):
    """Test that list reports includes category data."""
    from app.models.report import ReportPrivateDetails

    # Create category
    cat = Category(name="Wallet", slug="wallet", is_active=True)
    db.session.add(cat)
    db.session.commit()

    # Create user
    profile, auth_user = create_demo_user(
        email="category_user@kit.edu.in",
        password=password,
        usn=unique_usn(),
        role=UserRole.STUDENT
    )

    report = Report(
        report_type=ReportType.LOST,
        reporter_id=profile.id,
        item_name="Test Item",
        description="Test description",
        category_id=cat.id,
        status=ReportStatus.REPORTED,
    )
    db.session.add(report)
    db.session.commit()

    # Use separate client
    client = app.test_client()
    client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })

    response = client.get(f"/api/v1/reports/{report.id}")
    data = response.get_json()

    assert response.status_code == 200
    assert "category" in data["report"]
    assert data["report"]["category"]["name"] == "Wallet"


# === Type Endpoint Tests ===

def test_report_types_endpoint_no_auth(app):
    """Test that report types endpoint requires no authentication."""
    client = app.test_client()

    response = client.get("/api/v1/reports/types")

    assert response.status_code == 200
    data = response.get_json()
    assert "report_types" in data
    assert "report_statuses" in data
    assert "claim_statuses" in data
    assert "LOST" in data["report_types"]
    assert "FOUND" in data["report_types"]


# === Status History Endpoint Tests ===

def test_status_history_in_response(app, db, create_test_report, create_demo_user, password):
    """Test that status history is included in report response."""
    report, owner, _ = create_test_report()

    # Use separate client
    client = app.test_client()
    login_resp = client.post("/api/v1/auth/login", json={
        "email": owner.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Change status to create history
    client.post(f"/api/v1/reports/{report.id}/status", json={"status": "ACTIVE"}, headers={"X-CSRF-Token": csrf_token})

    response = client.get(f"/api/v1/reports/{report.id}")
    data = response.get_json()

    assert response.status_code == 200
    assert "status_history" in data["report"]
    assert len(data["report"]["status_history"]) >= 1

    history = data["report"]["status_history"][0]
    assert history["from_status"] == "REPORTED"
    assert history["to_status"] == "ACTIVE"


def test_status_history_sorted_by_changed_at(app, db, create_test_report, create_demo_user, password):
    """Test that status history is sorted by changed_at timestamp."""
    report, owner, _ = create_test_report()

    # Use separate client
    client = app.test_client()
    login_resp = client.post("/api/v1/auth/login", json={
        "email": owner.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Make multiple status changes
    client.post(f"/api/v1/reports/{report.id}/status", json={
        "status": "ACTIVE",
        "reason": "First change"
    }, headers={"X-CSRF-Token": csrf_token})
    client.post(f"/api/v1/reports/{report.id}/status", json={
        "status": "CLAIM_REQUESTED",
        "reason": "Second change"
    }, headers={"X-CSRF-Token": csrf_token})

    response = client.get(f"/api/v1/reports/{report.id}")
    data = response.get_json()

    assert response.status_code == 200
    history = data["report"]["status_history"]

    # Verify order (oldest first)
    assert history[0]["reason"] == "First change"
    assert history[1]["reason"] == "Second change"


# === Authorization Tests for Status Change ===

def test_non_owner_cannot_change_status(app, db, create_test_report, create_demo_user, password):
    """Test that non-owners cannot change report status (403)."""
    report, owner, _ = create_test_report()

    # Create another user who is NOT the owner - receive create_demo_user as fixture
    profile2, auth_user2 = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    # Use separate client
    client = app.test_client()
    login_resp = client.post("/api/v1/auth/login", json={
        "email": profile2.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Try to change status
    response = client.post(f"/api/v1/reports/{report.id}/status", json={
        "status": "ACTIVE"
    }, headers={"X-CSRF-Token": csrf_token})

    assert response.status_code == 403


def test_moderator_can_change_any_report_status(app, db, create_test_report, create_demo_user, password):
    """Test that moderators can change any report's status."""
    from app.models.report import Report as ReportModel

    # Create report owned by someone else
    report, owner, _ = create_test_report()

    # Create a MODERATOR user - receive create_demo_user as fixture
    profile, auth_user = create_demo_user(
        role=UserRole.MODERATOR,
        password=password,
        usn=unique_usn()
    )

    # Use separate client for MODERATOR
    client = app.test_client()
    login_resp = client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Change status should succeed
    response = client.post(f"/api/v1/reports/{report.id}/status", json={
        "status": "ACTIVE"
    }, headers={"X-CSRF-Token": csrf_token})

    assert response.status_code == 200


def test_invalid_json_returns_400(app, db, create_test_report, create_demo_user, password):
    """Test that non-JSON requests return 400."""
    report, owner, _ = create_test_report()

    # Use separate client
    client = app.test_client()
    login_resp = client.post("/api/v1/auth/login", json={
        "email": owner.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    # Send non-JSON data
    response = client.post(
        f"/api/v1/reports/{report.id}/status",
        data="{invalid json",
        content_type="application/json",
        headers={"X-CSRF-Token": csrf_token}
    )

    assert response.status_code == 400


def test_missing_status_returns_400(app, db, create_test_report, create_demo_user, password):
    """Test that missing status field returns 400."""
    report, owner, _ = create_test_report()

    # Use separate client
    client = app.test_client()
    login_resp = client.post("/api/v1/auth/login", json={
        "email": owner.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    response = client.post(f"/api/v1/reports/{report.id}/status",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )

    assert response.status_code == 400
    assert "status is required" in response.get_json()["message"]


def test_invalid_status_value_returns_400(app, db, create_test_report, create_demo_user, password):
    """Test that invalid status value returns 400."""
    report, owner, _ = create_test_report()

    # Use separate client
    client = app.test_client()
    login_resp = client.post("/api/v1/auth/login", json={
        "email": owner.email,
        "password": password
    })
    csrf_token = login_resp.get_json().get("csrf_token")

    response = client.post(f"/api/v1/reports/{report.id}/status",
        json={"status": "NOT_A_REAL_STATUS"},
        headers={"X-CSRF-Token": csrf_token}
    )

    assert response.status_code == 400


# === Delete Report Tests ===

def test_delete_report_requires_admin(app, db, create_demo_user, password, admin_user):
    """Test that deleting a report requires admin role (403 for regular users)."""
    from app.models.report import Report as ReportModel

    # Create a normal user and log them in - pass create_demo_user as fixture parameter
    user_profile, user_auth = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    # Create a report owned by someone else - use fixture pattern
    other_profile, _ = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )
    report = ReportModel(
        report_type=ReportType.LOST,
        reporter_id=other_profile.id,
        item_name="Test Item to Delete",
        description="Test",
        status=ReportStatus.REPORTED,
    )
    db.session.add(report)
    db.session.commit()

    # Use separate client for STUDENT
    client = app.test_client()

    # Login as STUDENT
    login_resp = client.post("/api/v1/auth/login", json={
        "email": user_profile.email,
        "password": password
    })
    assert login_resp.status_code == 200
    csrf_token = login_resp.get_json().get("csrf_token")

    # Try to delete - should fail with 403 because user is not admin (admin_required returns 403 for authenticated non-admins)
    # The delete endpoint uses @admin_required which checks if the authenticated user is admin
    response = client.delete(
        f"/api/v1/reports/{report.id}",
        json={},  # Need to pass empty json for CSRF validation
        headers={"X-CSRF-Token": csrf_token}
    )
    assert response.status_code == 403  # admin_required returns 403 for authenticated non-admins


def test_delete_report_succeeds_for_admin(app, db, create_demo_user, password, admin_user):
    """Test that admin can delete a report."""
    from app.models.report import Report as ReportModel

    client = app.test_client()
    admin_profile, admin_auth = admin_user

    # Create a report owned by someone else - use fixture pattern
    other_profile, _ = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )
    report = ReportModel(
        report_type=ReportType.LOST,
        reporter_id=other_profile.id,
        item_name="Test Item to Delete",
        description="Test",
        status=ReportStatus.REPORTED,
    )
    db.session.add(report)
    db.session.commit()

    # Login as ADMIN
    login_resp = client.post("/api/v1/auth/login", json={
        "email": admin_profile.email,
        "password": ADMIN_TEST_PASSWORD
    })
    assert login_resp.status_code == 200
    csrf_token = login_resp.get_json().get("csrf_token")

    # Delete should succeed - pass empty json for CSRF validation
    response = client.delete(
        f"/api/v1/reports/{report.id}",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert response.status_code == 200

    # Verify report is soft-deleted
    db.session.refresh(report)
    assert report.deleted_at is not None


def test_delete_nonexistent_report_returns_404(app, db, admin_user):
    """Test that deleting a nonexistent report returns 404."""
    client = app.test_client()
    admin_profile, admin_auth = admin_user

    # Login as ADMIN
    login_resp = client.post("/api/v1/auth/login", json={
        "email": admin_profile.email,
        "password": ADMIN_TEST_PASSWORD
    })
    assert login_resp.status_code == 200
    csrf_token = login_resp.get_json().get("csrf_token")

    # Try to delete nonexistent report - pass empty json for CSRF validation
    response = client.delete(
        "/api/v1/reports/99999",
        json={},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert response.status_code == 404


# === Mine Filter Tests ===

def test_mine_filter_returns_only_own_reports(app, db, create_demo_user, password):
    """Test that mine=true filter returns only the authenticated user's reports."""
    # Create two users with different reports
    profile1, _ = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )
    profile2, _ = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    # Create reports owned by profile1
    report1 = Report(
        report_type=ReportType.LOST,
        reporter_id=profile1.id,
        item_name="User 1 Report",
        description="Test",
        status=ReportStatus.REPORTED,
    )
    # Create reports owned by profile2
    report2 = Report(
        report_type=ReportType.FOUND,
        reporter_id=profile2.id,
        item_name="User 2 Report",
        description="Test",
        status=ReportStatus.REPORTED,
    )
    db.session.add_all([report1, report2])
    db.session.commit()

    # Login as profile1
    client = app.test_client()
    client.post("/api/v1/auth/login", json={
        "email": profile1.email,
        "password": password
    })

    # Use mine filter
    response = client.get("/api/v1/reports?mine=true")
    data = response.get_json()

    assert response.status_code == 200
    # Should only see report1
    assert data["pagination"]["total_items"] >= 1
    report_ids = [r["id"] for r in data["reports"]]
    assert report1.id in report_ids
    assert report2.id not in report_ids


def test_mine_filter_requires_auth(app):
    """Test that mine filter requires authentication."""
    client = app.test_client()
    response = client.get("/api/v1/reports?mine=true")
    assert response.status_code == 401


# === Admin Stats Endpoint Tests ===

def test_admin_stats_requires_auth(app):
    """Test that admin stats endpoint requires authentication (401)."""
    client = app.test_client()
    response = client.get("/api/v1/admin/stats")
    assert response.status_code == 401


def test_admin_stats_returns_403_for_student(app, db, create_demo_user, password):
    """Test that admin stats endpoint returns 403 for STUDENT users."""
    profile, _ = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )

    client = app.test_client()
    client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })

    response = client.get("/api/v1/admin/stats")
    assert response.status_code == 403


def test_admin_stats_returns_403_for_staff(app, db, create_demo_user, password):
    """Test that admin stats endpoint returns 403 for STAFF users."""
    profile, _ = create_demo_user(
        role=UserRole.STAFF,
        password=password,
        usn=unique_usn()
    )

    client = app.test_client()
    client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })

    response = client.get("/api/v1/admin/stats")
    assert response.status_code == 403


def test_admin_stats_returns_403_for_moderator(app, db, create_demo_user, password):
    """Test that admin stats endpoint returns 403 for MODERATOR users."""
    profile, _ = create_demo_user(
        role=UserRole.MODERATOR,
        password=password,
        usn=unique_usn()
    )

    client = app.test_client()
    client.post("/api/v1/auth/login", json={
        "email": profile.email,
        "password": password
    })

    response = client.get("/api/v1/admin/stats")
    assert response.status_code == 403


def test_admin_stats_succeeds_for_admin(app, db, admin_user):
    """Test that admin stats endpoint succeeds for ADMIN users."""
    client = app.test_client()
    admin_profile, _ = admin_user

    client.post("/api/v1/auth/login", json={
        "email": admin_profile.email,
        "password": ADMIN_TEST_PASSWORD
    })

    response = client.get("/api/v1/admin/stats")
    data = response.get_json()

    assert response.status_code == 200
    assert "totalUsers" in data
    assert "pendingRegistrations" in data
    assert "totalReports" in data
    assert "lostItems" in data
    assert "foundItems" in data


def test_admin_stats_includes_pending_registrations(app, db, admin_user):
    """Test that admin stats includes pending registrations count."""
    from app.models.user import UserProfile

    client = app.test_client()
    admin_profile, _ = admin_user

    # Create a pending user (not approved)
    pending_profile = UserProfile(
        email="pending@test.kit.edu.in",
        display_name="Pending User",
        role=UserRole.STUDENT,
        is_demo=True,
        registration_approved=False,
    )
    db.session.add(pending_profile)
    db.session.commit()

    client.post("/api/v1/auth/login", json={
        "email": admin_profile.email,
        "password": ADMIN_TEST_PASSWORD
    })

    response = client.get("/api/v1/admin/stats")
    data = response.get_json()

    assert response.status_code == 200
    assert data["pendingRegistrations"] >= 1


# === Workflow Proof Test ===

def test_role_based_workflow_proof(app, db, create_demo_user, password):
    """
    Workflow proof test: Simulate a complete workflow showing role-based access.

    This test demonstrates:
    1. STUDENT cannot access admin endpoints (403)
    2. STUDENT can access their own reports via mine filter
    3. ADMIN can access admin stats
    4. ADMIN can change any report status
    """
    # Create users
    student_profile, _ = create_demo_user(
        role=UserRole.STUDENT,
        password=password,
        usn=unique_usn()
    )
    admin_profile, _ = create_demo_user(
        role=UserRole.ADMIN,
        password=password,
        usn=unique_usn()
    )

    # Create a report owned by student
    report = Report(
        report_type=ReportType.LOST,
        reporter_id=student_profile.id,
        item_name="Student's Lost Item",
        description="Test item",
        status=ReportStatus.REPORTED,
    )
    db.session.add(report)
    db.session.commit()

    client = app.test_client()

    # 1. STUDENT cannot access admin stats (403)
    client.post("/api/v1/auth/login", json={
        "email": student_profile.email,
        "password": password
    })
    response = client.get("/api/v1/admin/stats")
    assert response.status_code == 403, "STUDENT should not access admin stats"

    # 2. STUDENT can use mine filter to see their own reports
    response = client.get("/api/v1/reports?mine=true")
    data = response.get_json()
    assert response.status_code == 200
    report_ids = [r["id"] for r in data["reports"]]
    assert report.id in report_ids, "Owner should see their own report via mine filter"

    # 3. LOGIN as ADMIN
    client.post("/api/v1/auth/login", json={
        "email": admin_profile.email,
        "password": password
    })

    # 4. ADMIN can access admin stats
    response = client.get("/api/v1/admin/stats")
    assert response.status_code == 200, "ADMIN should access admin stats"
    data = response.get_json()
    assert data["totalUsers"] >= 1
    assert data["totalReports"] >= 1

    # 5. ADMIN can change student's report status
    csrf_token = client.post("/api/v1/auth/login", json={
        "email": admin_profile.email,
        "password": password
    }).get_json().get("csrf_token")

    response = client.post(f"/api/v1/reports/{report.id}/status",
        json={"status": "ACTIVE"},
        headers={"X-CSRF-Token": csrf_token}
    )
    assert response.status_code == 200, "ADMIN should be able to change any report status"

    # Verify status changed
    db.session.refresh(report)
    assert report.status == ReportStatus.ACTIVE
