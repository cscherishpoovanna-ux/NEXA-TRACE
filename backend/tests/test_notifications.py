"""
backend/tests/test_notifications.py
Tests for notifications API endpoints and notification triggers.
"""

import pytest
from datetime import UTC, datetime

from app import db
from app.models.user import UserProfile, UserRole
from app.models.report import Report, ReportStatus, ReportType, Claim, ClaimStatus
from app.models.notification import Notification, NotificationType
from app.models.handover import Handover, HandoverStatus
from app.utils.notifications import notify


class TestNotificationsUnauthenticated:
    """Tests for unauthenticated access to notifications endpoints."""

    def test_list_notifications_requires_auth(self, client):
        response = client.get("/api/v1/notifications")
        assert response.status_code == 401

    def test_unread_count_requires_auth(self, client):
        response = client.get("/api/v1/notifications/unread-count")
        assert response.status_code == 401

    def test_mark_as_read_requires_auth(self, client):
        response = client.patch("/api/v1/notifications/1/read")
        assert response.status_code == 401

    def test_mark_all_read_requires_auth(self, client):
        response = client.post("/api/v1/notifications/read-all")
        assert response.status_code == 401


class TestNotificationsUserIsolation:
    """Tests that users only see their own notifications."""

    def test_user_only_sees_own_notifications(self, client, create_demo_user, db):
        """Create notifications for two users, verify isolation."""
        # Create two users
        user1, _ = create_demo_user(usn="1NT21CS001", email="user1@test.com", password="Test@123")
        user2, _ = create_demo_user(usn="1NT21CS002", email="user2@test.com", password="Test@123")

        # Create notifications for both users
        notif1 = Notification(
            user_id=user1.id,
            type=NotificationType.CLAIM_SUBMITTED,
            title="Test 1",
            message="Message 1",
        )
        notif2 = Notification(
            user_id=user2.id,
            type=NotificationType.CLAIM_SUBMITTED,
            title="Test 2",
            message="Message 2",
        )
        db.session.add_all([notif1, notif2])
        db.session.commit()

        # Login as user1
        client.post("/api/v1/auth/login", json={"email": "user1@test.com", "password": "Test@123"})

        # List notifications - should only see user1's
        response = client.get("/api/v1/notifications")
        assert response.status_code == 200
        data = response.get_json()
        assert data["total"] == 1
        assert data["notifications"][0]["title"] == "Test 1"

        # Unread count - should only count user1's
        response = client.get("/api/v1/notifications/unread-count")
        assert response.status_code == 200
        data = response.get_json()
        assert data["unread_count"] == 1

    def test_mark_as_read_only_own_notifications(self, client, create_demo_user, db):
        """User cannot mark another user's notification as read."""
        user1, _ = create_demo_user(usn="1NT21CS001", email="user1@test.com", password="Test@123")
        user2, _ = create_demo_user(usn="1NT21CS002", email="user2@test.com", password="Test@123")

        notif = Notification(
            user_id=user2.id,
            type=NotificationType.CLAIM_SUBMITTED,
            title="User2's notification",
            message="Should not be accessible",
        )
        db.session.add(notif)
        db.session.commit()

        # Login as user1
        response = client.post("/api/v1/auth/login", json={"email": "user1@test.com", "password": "Test@123"})
        csrf_token = response.get_json().get("csrf_token") or "test"

        # Try to mark user2's notification as read - should 404
        response = client.patch(
            f"/api/v1/notifications/{notif.id}/read",
            json={},
            headers={"X-CSRF-Token": csrf_token},
        )
        # Returns 404 because not found for user1
        assert response.status_code == 404


class TestNotificationsUnreadCount:
    """Tests for unread count accuracy."""

    def test_unread_count_accuracy(self, client, create_demo_user, db):
        """Unread count should only count unread notifications."""
        user, _ = create_demo_user(usn="1NT21CS001", email="user@test.com", password="Test@123")

        # Create 3 unread, 2 read
        for i in range(3):
            db.session.add(Notification(
                user_id=user.id,
                type=NotificationType.CLAIM_SUBMITTED,
                title=f"Unread {i}",
                message="Unread",
                is_read=False,
            ))
        for i in range(2):
            db.session.add(Notification(
                user_id=user.id,
                type=NotificationType.CLAIM_APPROVED,
                title=f"Read {i}",
                message="Read",
                is_read=True,
                read_at=datetime.now(UTC),
            ))
        db.session.commit()

        client.post("/api/v1/auth/login", json={"email": "user@test.com", "password": "Test@123"})

        response = client.get("/api/v1/notifications/unread-count")
        assert response.status_code == 200
        data = response.get_json()
        assert data["unread_count"] == 3


class TestNotificationsMarkAsRead:
    """Tests for marking notifications as read."""

    def test_mark_single_notification_read(self, client, create_demo_user, db):
        """Mark a single notification as read."""
        user, _ = create_demo_user(usn="1NT21CS001", email="user@test.com", password="Test@123")

        notif = Notification(
            user_id=user.id,
            type=NotificationType.CLAIM_SUBMITTED,
            title="Test",
            message="Test message",
            is_read=False,
        )
        db.session.add(notif)
        db.session.commit()

        response = client.post("/api/v1/auth/login", json={"email": "user@test.com", "password": "Test@123"})
        csrf_token = response.get_json().get("csrf_token") or "test"

        response = client.patch(
            f"/api/v1/notifications/{notif.id}/read",
            json={},
            headers={"X-CSRF-Token": csrf_token},
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["notification"]["is_read"] is True
        assert data["notification"]["read_at"] is not None

        # Verify in database
        db.session.refresh(notif)
        assert notif.is_read is True
        assert notif.read_at is not None

    def test_mark_all_read(self, client, create_demo_user, db):
        """Mark all unread notifications as read."""
        user, _ = create_demo_user(usn="1NT21CS001", email="user@test.com", password="Test@123")

        for i in range(5):
            db.session.add(Notification(
                user_id=user.id,
                type=NotificationType.CLAIM_SUBMITTED,
                title=f"Test {i}",
                message="Test",
                is_read=False,
            ))
        db.session.commit()

        response = client.post("/api/v1/auth/login", json={"email": "user@test.com", "password": "Test@123"})
        csrf_token = response.get_json().get("csrf_token") or "test"

        response = client.post(
            "/api/v1/notifications/read-all",
            json={},
            headers={"X-CSRF-Token": csrf_token},
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["count"] == 5

        # Verify all are read
        unread = Notification.query.filter_by(user_id=user.id, is_read=False).count()
        assert unread == 0


class TestNotificationsPagination:
    """Tests for pagination and filtering."""

    def test_pagination(self, client, create_demo_user, db):
        """Test pagination works correctly."""
        user, _ = create_demo_user(usn="1NT21CS001", email="user@test.com", password="Test@123")

        for i in range(25):
            db.session.add(Notification(
                user_id=user.id,
                type=NotificationType.CLAIM_SUBMITTED,
                title=f"Notification {i}",
                message="Test",
                is_read=False,
            ))
        db.session.commit()

        client.post("/api/v1/auth/login", json={"email": "user@test.com", "password": "Test@123"})

        # Page 1
        response = client.get("/api/v1/notifications?page=1&per_page=10")
        assert response.status_code == 200
        data = response.get_json()
        assert len(data["notifications"]) == 10
        assert data["total"] == 25
        assert data["total_pages"] == 3

        # Page 2
        response = client.get("/api/v1/notifications?page=2&per_page=10")
        assert response.status_code == 200
        data = response.get_json()
        assert len(data["notifications"]) == 10

        # Page 3
        response = client.get("/api/v1/notifications?page=3&per_page=10")
        assert response.status_code == 200
        data = response.get_json()
        assert len(data["notifications"]) == 5

    def test_filter_by_read_status(self, client, create_demo_user, db):
        """Filter by is_read query param."""
        user, _ = create_demo_user(usn="1NT21CS001", email="user@test.com", password="Test@123")

        db.session.add(Notification(
            user_id=user.id, type=NotificationType.CLAIM_SUBMITTED,
            title="Unread", message="", is_read=False
        ))
        db.session.add(Notification(
            user_id=user.id, type=NotificationType.CLAIM_SUBMITTED,
            title="Read", message="", is_read=True, read_at=datetime.now(UTC)
        ))
        db.session.commit()

        client.post("/api/v1/auth/login", json={"email": "user@test.com", "password": "Test@123"})

        response = client.get("/api/v1/notifications?is_read=false")
        data = response.get_json()
        assert data["total"] == 1
        assert data["notifications"][0]["title"] == "Unread"

        response = client.get("/api/v1/notifications?is_read=true")
        data = response.get_json()
        assert data["total"] == 1
        assert data["notifications"][0]["title"] == "Read"

    def test_filter_by_type(self, client, create_demo_user, db):
        """Filter by notification type."""
        user, _ = create_demo_user(usn="1NT21CS001", email="user@test.com", password="Test@123")

        db.session.add(Notification(
            user_id=user.id, type=NotificationType.CLAIM_SUBMITTED,
            title="Claim", message=""
        ))
        db.session.add(Notification(
            user_id=user.id, type=NotificationType.CLAIM_APPROVED,
            title="Approved", message=""
        ))
        db.session.commit()

        client.post("/api/v1/auth/login", json={"email": "user@test.com", "password": "Test@123"})

        response = client.get("/api/v1/notifications?type=CLAIM_SUBMITTED")
        data = response.get_json()
        assert data["total"] == 1
        assert data["notifications"][0]["type"] == "CLAIM_SUBMITTED"


class TestNotificationTriggers:
    """End-to-end tests for notification triggers."""

    def test_claim_created_notifies_report_owner(self, client, create_demo_user, db):
        """Creating a claim should notify the report owner (finder)."""
        # Create finder (report owner)
        finder, _ = create_demo_user(usn="1NT21CS001", email="finder@test.com", password="Test@123")
        # Create claimant
        claimant, _ = create_demo_user(usn="1NT21CS002", email="claimant@test.com", password="Test@123")

        # Create a FOUND report by finder
        report = Report(
            reporter_id=finder.id,
            report_type=ReportType.FOUND,
            item_name="Found iPhone",
            description="Black iPhone 13",
            category_id=1,
            location_id=1,
            status=ReportStatus.ACTIVE,
        )
        db.session.add(report)
        db.session.commit()

        # Login as claimant and create claim
        response = client.post("/api/v1/auth/login", json={"email": "claimant@test.com", "password": "Test@123"})
        csrf_token = response.get_json().get("csrf_token") or "test"

        response = client.post("/api/v1/claims", json={
            "report_id": report.id,
            "claim_note": "This is mine",
        }, headers={"X-CSRF-Token": csrf_token})
        assert response.status_code == 201

        # Check finder has notification
        notif = Notification.query.filter_by(
            user_id=finder.id,
            type=NotificationType.CLAIM_SUBMITTED
        ).first()
        assert notif is not None
        assert "Found iPhone" in notif.message
        assert notif.claim_id is not None
        assert notif.report_id == report.id

    def test_claim_approved_notifies_claimant(self, client, create_demo_user, db):
        """Approving a claim should notify the claimant."""
        # Setup users
        finder, _ = create_demo_user(usn="1NT21CS001", email="finder@test.com", role=UserRole.STUDENT, password="Test@123")
        claimant, _ = create_demo_user(usn="1NT21CS002", email="claimant@test.com", password="Test@123")
        admin, _ = create_demo_user(usn="1NT21CS003", email="admin@test.com", role=UserRole.ADMIN, password="Test@123")

        # Create report and claim
        report = Report(
            reporter_id=finder.id,
            report_type=ReportType.FOUND,
            item_name="Found Wallet",
            description="Brown leather wallet",
            category_id=1,
            location_id=1,
            status=ReportStatus.ACTIVE,
        )
        db.session.add(report)
        db.session.commit()

        claim = Claim(
            report_id=report.id,
            claimant_id=claimant.id,
            claim_note="My wallet",
            status=ClaimStatus.PENDING,
        )
        db.session.add(claim)
        db.session.commit()

        # Login as admin and approve claim
        response = client.post("/api/v1/auth/login", json={"email": "admin@test.com", "password": "Test@123"})
        csrf_token = response.get_json().get("csrf_token") or "test"

        response = client.patch(
            f"/api/v1/claims/{claim.id}",
            json={"status": "APPROVED", "reviewer_note": "Verified"},
            headers={"X-CSRF-Token": csrf_token},
        )
        assert response.status_code == 200

        # Check claimant has notification
        notif = Notification.query.filter_by(
            user_id=claimant.id,
            type=NotificationType.CLAIM_APPROVED
        ).first()
        assert notif is not None
        assert "Wallet" in notif.message
        assert "approved" in notif.message.lower()

    def test_claim_rejected_notifies_claimant(self, client, create_demo_user, db):
        """Rejecting a claim should notify the claimant."""
        finder, _ = create_demo_user(usn="1NT21CS001", email="finder@test.com", password="Test@123")
        claimant, _ = create_demo_user(usn="1NT21CS002", email="claimant@test.com", password="Test@123")
        admin, _ = create_demo_user(usn="1NT21CS003", email="admin@test.com", role=UserRole.ADMIN, password="Test@123")

        report = Report(
            reporter_id=finder.id,
            report_type=ReportType.FOUND,
            item_name="Found Keys",
            description="Car keys",
            category_id=1,
            location_id=1,
            status=ReportStatus.ACTIVE,
        )
        db.session.add(report)
        db.session.commit()

        claim = Claim(
            report_id=report.id,
            claimant_id=claimant.id,
            claim_note="My keys",
            status=ClaimStatus.PENDING,
        )
        db.session.add(claim)
        db.session.commit()

        response = client.post("/api/v1/auth/login", json={"email": "admin@test.com", "password": "Test@123"})
        csrf_token = response.get_json().get("csrf_token") or "test"

        response = client.patch(
            f"/api/v1/claims/{claim.id}",
            json={"status": "REJECTED", "reviewer_note": "Not matching"},
            headers={"X-CSRF-Token": csrf_token},
        )
        assert response.status_code == 200

        notif = Notification.query.filter_by(
            user_id=claimant.id,
            type=NotificationType.CLAIM_REJECTED
        ).first()
        assert notif is not None
        assert "rejected" in notif.message.lower()
        assert "Not matching" in notif.message

    def test_handover_confirmed_notifies_both(self, client, create_demo_user, db):
        """Confirming handover should notify both finder and claimant."""
        finder, _ = create_demo_user(usn="1NT21CS001", email="finder@test.com", password="Test@123")
        claimant, _ = create_demo_user(usn="1NT21CS002", email="claimant@test.com", password="Test@123")
        admin, _ = create_demo_user(usn="1NT21CS003", email="admin@test.com", role=UserRole.ADMIN, password="Test@123")

        # Create report, claim, handover
        report = Report(
            reporter_id=finder.id,
            report_type=ReportType.FOUND,
            item_name="Found Bag",
            description="Blue backpack",
            category_id=1,
            location_id=1,
            status=ReportStatus.APPROVED,
        )
        db.session.add(report)
        db.session.commit()

        claim = Claim(
            report_id=report.id,
            claimant_id=claimant.id,
            claim_note="My bag",
            status=ClaimStatus.APPROVED,
        )
        db.session.add(claim)
        db.session.commit()

        # Create handover token
        response = client.post("/api/v1/auth/login", json={"email": "admin@test.com", "password": "Test@123"})
        csrf_token = response.get_json().get("csrf_token") or "test"

        response = client.post(
            f"/api/v1/claims/{claim.id}/handover",
            json={},
            headers={"X-CSRF-Token": csrf_token},
        )
        assert response.status_code == 201
        token = response.get_json()["token"]

        # Login as claimant and confirm handover
        response = client.post("/api/v1/auth/login", json={"email": "claimant@test.com", "password": "Test@123"})
        csrf_token = response.get_json().get("csrf_token") or "test"

        response = client.post(
            "/api/v1/handover/confirm",
            json={"token": token},
            headers={"X-CSRF-Token": csrf_token, "Content-Type": "application/json"},
        )
        assert response.status_code == 200

        # Both users should have notifications
        finder_notif = Notification.query.filter_by(
            user_id=finder.id,
            type=NotificationType.HANDOVER_CONFIRMED
        ).first()
        assert finder_notif is not None
        assert "Bag" in finder_notif.message

        claimant_notif = Notification.query.filter_by(
            user_id=claimant.id,
            type=NotificationType.HANDOVER_CONFIRMED
        ).first()
        assert claimant_notif is not None
        assert "Bag" in claimant_notif.message

    def test_registration_approved_notifies_user(self, client, create_demo_user, db):
        """Approving registration should notify the user."""
        user, _ = create_demo_user(usn="1NT21CS001", email="newuser@test.com", password="Test@123", registration_approved=False, is_demo=False)
        admin, _ = create_demo_user(usn="1NT21CS002", email="admin@test.com", role=UserRole.ADMIN, password="Test@123")

        # Approve registration
        response = client.post("/api/v1/auth/login", json={"email": "admin@test.com", "password": "Test@123"})
        csrf_token = response.get_json().get("csrf_token") or "test"

        response = client.post(
            f"/api/v1/admin/registrations/{user.id}/approve",
            json={},
            headers={"X-CSRF-Token": csrf_token},
        )
        assert response.status_code == 200

        notif = Notification.query.filter_by(
            user_id=user.id,
            type=NotificationType.REGISTRATION_COMPLETED
        ).first()
        assert notif is not None
        assert "Approved" in notif.title

    def test_registration_rejected_notifies_user(self, client, create_demo_user, db):
        """Rejecting registration should notify the user."""
        user, _ = create_demo_user(usn="1NT21CS001", email="newuser@test.com", password="Test@123", registration_approved=False, is_demo=False)
        admin, _ = create_demo_user(usn="1NT21CS002", email="admin@test.com", role=UserRole.ADMIN, password="Test@123")

        response = client.post("/api/v1/auth/login", json={"email": "admin@test.com", "password": "Test@123"})
        csrf_token = response.get_json().get("csrf_token") or "test"

        response = client.post(
            f"/api/v1/admin/registrations/{user.id}/reject",
            json={"reason": "Invalid documents"},
            headers={"X-CSRF-Token": csrf_token},
        )
        assert response.status_code == 200

        notif = Notification.query.filter_by(
            user_id=user.id,
            type=NotificationType.REGISTRATION_COMPLETED
        ).first()
        assert notif is not None
        assert "Rejected" in notif.title
        assert "Invalid documents" in notif.message


class TestNotifyHelper:
    """Tests for the notify() helper function."""

    def test_notify_creates_notification(self, app, create_demo_user, db):
        """notify() should create a Notification record."""
        user, _ = create_demo_user(usn="1NT21CS001", email="user@test.com", password="Test@123")

        with app.app_context():
            result = notify(
                user_id=user.id,
                notification_type=NotificationType.CLAIM_SUBMITTED,
                title="Test Title",
                message="Test message",
                claim_id=1,
                report_id=2,
            )

        assert result is not None
        assert result.user_id == user.id
        assert result.type == NotificationType.CLAIM_SUBMITTED
        assert result.title == "Test Title"
        assert result.message == "Test message"
        assert result.claim_id == 1
        assert result.report_id == 2
        assert result.is_read is False

    def test_notify_returns_none_for_invalid_user(self, app, db):
        """notify() should return None for non-existent user."""
        with app.app_context():
            result = notify(
                user_id=99999,
                notification_type=NotificationType.CLAIM_SUBMITTED,
                title="Test",
                message="Test",
            )
        assert result is None

    def test_notify_with_optional_fields(self, app, create_demo_user, db):
        """notify() should handle optional claim_id and report_id."""
        user, _ = create_demo_user(usn="1NT21CS001", email="user@test.com", password="Test@123")

        with app.app_context():
            result = notify(
                user_id=user.id,
                notification_type=NotificationType.CLAIM_SUBMITTED,
                title="Test",
                message="Test",
            )

        assert result.claim_id is None
        assert result.report_id is None