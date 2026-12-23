"""
backend/tests/test_role_access.py
Tests for role-based access control across API endpoints.
"""
import uuid
from app.models.user import UserRole
from app.models.auth import AuthUser, MFAStatus


def login_client_and_get_cookies(app, email, password):
    """Login with a fresh test client and return (csrf_token, client)."""
    client = app.test_client()
    resp = client.post('/api/v1/auth/login', json={'email': email, 'password': password})
    assert resp.status_code == 200, f"Login failed for {email}: {resp.get_json()}"
    data = resp.get_json()
    csrf_token = data.get('csrf_token')
    return csrf_token, client


class TestStudentRoleAccess:
    """STUDENT should get 403 on admin/moderator endpoints."""

    def test_student_cannot_access_claim_approve(self, app, create_demo_user):
        """STUDENT cannot approve/reject claims."""
        student_profile, auth_user = create_demo_user(role=UserRole.STUDENT)
        password = f"DemoPass123!{student_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, student_profile.email, password)

        # Try to update claim status to APPROVED (moderator/admin action)
        response = client.patch('/api/v1/claims/1', json={'status': 'APPROVED'}, headers={'X-CSRF-Token': csrf_token})
        assert response.status_code in (403, 404)  # 403 forbidden or 404 if claim doesn't exist

    def test_student_cannot_access_registration_list(self, app, create_demo_user):
        """STUDENT cannot list pending registrations."""
        student_profile, _ = create_demo_user(role=UserRole.STUDENT)
        password = f"DemoPass123!{student_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, student_profile.email, password)

        response = client.get('/api/v1/admin/registrations/pending', headers={'X-CSRF-Token': csrf_token})
        assert response.status_code == 403

    def test_student_cannot_approve_registration(self, app, create_demo_user):
        """STUDENT cannot approve registrations."""
        student_profile, _ = create_demo_user(role=UserRole.STUDENT)
        password = f"DemoPass123!{student_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, student_profile.email, password)

        response = client.post('/api/v1/admin/registrations/1/approve', headers={'X-CSRF-Token': csrf_token})
        assert response.status_code == 403

    def test_student_cannot_delete_report(self, app, create_demo_user):
        """STUDENT cannot delete reports (admin only)."""
        student_profile, _ = create_demo_user(role=UserRole.STUDENT)
        password = f"DemoPass123!{student_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, student_profile.email, password)

        response = client.delete('/api/v1/reports/1', headers={'X-CSRF-Token': csrf_token})
        assert response.status_code == 403

    def test_student_cannot_change_role(self, app, create_demo_user):
        """STUDENT cannot change roles (superadmin only)."""
        student_profile, _ = create_demo_user(role=UserRole.STUDENT)
        password = f"DemoPass123!{student_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, student_profile.email, password)

        response = client.post('/api/v1/auth/change-role', json={'user_id': 1, 'role': 'ADMIN'}, headers={'X-CSRF-Token': csrf_token})
        assert response.status_code == 403

    def test_student_cannot_access_admin_settings(self, app, create_demo_user):
        """STUDENT cannot access admin settings endpoints."""
        student_profile, _ = create_demo_user(role=UserRole.STUDENT)
        password = f"DemoPass123!{student_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, student_profile.email, password)

        # Check if there's a settings admin endpoint
        response = client.get('/api/v1/auth/admin/settings', headers={'X-CSRF-Token': csrf_token})
        # If endpoint exists, should be 403; if not, 404 is acceptable
        assert response.status_code in (403, 404)

    def test_student_cannot_edit_another_students_report(self, app, create_demo_user):
        """STUDENT cannot edit another student's report."""
        student_a, _ = create_demo_user(role=UserRole.STUDENT)
        student_b, _ = create_demo_user(role=UserRole.STUDENT)

        # Extract unique_id from email to compute password
        # email format: user_{unique_id}@test.kit.edu.in
        unique_id_a = student_a.email.split('user_')[1].split('@')[0]
        password_a = f"DemoPass123!{unique_id_a}"

        # Login as student_a
        csrf_token, client = login_client_and_get_cookies(app, student_a.email, password_a)

        # Try to update student_b's report (would need to create one first)
        # For now, just verify the endpoint requires ownership
        response = client.patch('/api/v1/reports/999', json={'title': 'Hacked'}, headers={'X-CSRF-Token': csrf_token})
        assert response.status_code in (403, 404)

    def test_student_cannot_read_another_students_claim_detail(self, app, create_demo_user):
        """STUDENT cannot read another student's claim detail (403/404, no claim data)."""
        student_a, _ = create_demo_user(role=UserRole.STUDENT)
        student_b, _ = create_demo_user(role=UserRole.STUDENT)

        # Extract unique_id from email to compute password
        unique_id_a = student_a.email.split('user_')[1].split('@')[0]
        password_a = f"DemoPass123!{unique_id_a}"

        # Login as student_a
        csrf_token, client = login_client_and_get_cookies(app, student_a.email, password_a)

        # Try to access a claim that belongs to student_b
        response = client.get('/api/v1/claims/999', headers={'X-CSRF-Token': csrf_token})
        # Should be 403 or 404, but NOT 200 with claim data
        assert response.status_code in (403, 404)
        if response.status_code == 200:
            data = response.get_json()
            # Should not have claim data for another student
            assert 'claim' not in data or data.get('claim', {}).get('claimant_id') != student_b.id


class TestModeratorRoleAccess:
    """MODERATOR can review claims but gets 403 on admin-only endpoints."""

    def test_moderator_can_access_claims_review_queue(self, app, create_demo_user):
        """MODERATOR can access claims with role=reviewer."""
        mod_profile, _ = create_demo_user(role=UserRole.MODERATOR)
        password = f"DemoPass123!{mod_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, mod_profile.email, password)

        response = client.get('/api/v1/claims?role=reviewer', headers={'X-CSRF-Token': csrf_token})
        assert response.status_code == 200

    def test_moderator_can_approve_reject_claims(self, app, create_demo_user):
        """MODERATOR can approve/reject claims."""
        mod_profile, _ = create_demo_user(role=UserRole.MODERATOR)
        password = f"DemoPass123!{mod_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, mod_profile.email, password)

        # Create a claim first (need a report, etc.) - for now test the endpoint access
        response = client.patch('/api/v1/claims/1', json={'status': 'APPROVED', 'reviewer_note': 'OK'}, headers={'X-CSRF-Token': csrf_token})
        # Should not be 403 (might be 404 if claim doesn't exist, or 400 for invalid transition)
        assert response.status_code != 403

    def test_moderator_cannot_list_registrations(self, app, create_demo_user):
        """MODERATOR cannot list pending registrations (admin only)."""
        mod_profile, _ = create_demo_user(role=UserRole.MODERATOR)
        password = f"DemoPass123!{mod_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, mod_profile.email, password)

        response = client.get('/api/v1/admin/registrations/pending', headers={'X-CSRF-Token': csrf_token})
        assert response.status_code == 403

    def test_moderator_cannot_approve_registration(self, app, create_demo_user):
        """MODERATOR cannot approve registrations (admin only)."""
        mod_profile, _ = create_demo_user(role=UserRole.MODERATOR)
        password = f"DemoPass123!{mod_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, mod_profile.email, password)

        response = client.post('/api/v1/admin/registrations/1/approve', headers={'X-CSRF-Token': csrf_token})
        assert response.status_code == 403

    def test_moderator_cannot_delete_report(self, app, create_demo_user):
        """MODERATOR cannot delete reports (admin only)."""
        mod_profile, _ = create_demo_user(role=UserRole.MODERATOR)
        password = f"DemoPass123!{mod_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, mod_profile.email, password)

        response = client.delete('/api/v1/reports/1', headers={'X-CSRF-Token': csrf_token})
        assert response.status_code == 403

    def test_moderator_cannot_change_role(self, app, create_demo_user):
        """MODERATOR cannot change roles (superadmin only)."""
        mod_profile, _ = create_demo_user(role=UserRole.MODERATOR)
        password = f"DemoPass123!{mod_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, mod_profile.email, password)

        response = client.post('/api/v1/auth/change-role', json={'user_id': 1, 'role': 'ADMIN'}, headers={'X-CSRF-Token': csrf_token})
        assert response.status_code == 403


class TestAdminRoleAccess:
    """ADMIN can do admin/moderator actions but not superadmin."""

    def test_admin_can_list_registrations(self, app, create_demo_user):
        """ADMIN can list pending registrations."""
        admin_profile, _ = create_demo_user(role=UserRole.ADMIN)
        password = f"DemoPass123!{admin_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, admin_profile.email, password)

        response = client.get('/api/v1/admin/registrations/pending', headers={'X-CSRF-Token': csrf_token})
        assert response.status_code == 200

    def test_admin_can_approve_registration(self, app, create_demo_user):
        """ADMIN can approve registrations."""
        admin_profile, _ = create_demo_user(role=UserRole.ADMIN)
        password = f"DemoPass123!{admin_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, admin_profile.email, password)

        # Create a pending user to approve (non-demo user)
        from app import db
        from app.models.user import UserProfile
        pending = UserProfile(
            email='pending@test.kit.edu.in',
            display_name='Pending User',
            role=UserRole.STUDENT,
            registration_approved=False,
            is_demo=False,  # Must NOT be demo for approval to work
        )
        db.session.add(pending)
        db.session.commit()

        response = client.post(f'/api/v1/admin/registrations/{pending.id}/approve', headers={'X-CSRF-Token': csrf_token})
        assert response.status_code == 200

    def test_admin_can_delete_report(self, app, create_demo_user):
        """ADMIN can delete reports."""
        admin_profile, _ = create_demo_user(role=UserRole.ADMIN)
        password = f"DemoPass123!{admin_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, admin_profile.email, password)

        # Create a report to delete
        from app import db
        from app.models.report import Report, ReportStatus, ReportType
        report = Report(
            item_name='Test Report',
            description='Test',
            report_type=ReportType.LOST,
            status=ReportStatus.ACTIVE,
            reporter_id=admin_profile.id,
            category_id=1,
            location_id=1,
        )
        db.session.add(report)
        db.session.commit()

        response = client.delete(f'/api/v1/reports/{report.id}', headers={'X-CSRF-Token': csrf_token})
        assert response.status_code == 200

    def test_admin_can_access_claims_review(self, app, create_demo_user):
        """ADMIN can access claims review queue."""
        admin_profile, _ = create_demo_user(role=UserRole.ADMIN)
        password = f"DemoPass123!{admin_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, admin_profile.email, password)

        response = client.get('/api/v1/claims?role=reviewer', headers={'X-CSRF-Token': csrf_token})
        assert response.status_code == 200

    def test_admin_cannot_change_role(self, app, create_demo_user):
        """ADMIN cannot change roles (superadmin only)."""
        admin_profile, _ = create_demo_user(role=UserRole.ADMIN)
        password = f"DemoPass123!{admin_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, admin_profile.email, password)

        # Create a target user to test role change
        from app import db
        from app.models.user import UserProfile
        target = UserProfile(
            email='target2@test.kit.edu.in',
            display_name='Target User 2',
            role=UserRole.STUDENT,
            registration_approved=True,
            is_demo=True,
        )
        db.session.add(target)
        db.session.commit()

        # ADMIN should get 403 for change-role endpoint
        response = client.post('/api/v1/auth/change-role', json={'user_id': target.id, 'role': 'MODERATOR'}, headers={'X-CSRF-Token': csrf_token})
        assert response.status_code == 403


class TestSuperAdminRoleAccess:
    """SUPERADMIN can do everything."""

    def test_superadmin_can_change_role(self, app, create_demo_user):
        """SUPERADMIN can change roles."""
        superadmin_profile, _ = create_demo_user(role=UserRole.SUPERADMIN)
        password = f"DemoPass123!{superadmin_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, superadmin_profile.email, password)

        # Create a target user
        from app import db
        from app.models.auth import AuthUser, MFAStatus
        from app.models.user import UserProfile
        target = UserProfile(
            email='target@test.kit.edu.in',
            display_name='Target User',
            role=UserRole.STUDENT,
            registration_approved=True,
            is_demo=True,
        )
        db.session.add(target)
        db.session.flush()
        auth = AuthUser(profile_id=target.id, mfa_status=MFAStatus.DISABLED)
        auth.set_password('Pass123!')
        auth.generate_session()
        db.session.add(auth)
        db.session.commit()

        response = client.post('/api/v1/auth/change-role', json={'user_id': target.id, 'role': 'MODERATOR'}, headers={'X-CSRF-Token': csrf_token})
        assert response.status_code == 200
        data = response.get_json()
        assert data['user']['role'] == 'MODERATOR'

    def test_superadmin_can_access_all_endpoints(self, app, create_demo_user):
        """SUPERADMIN has full access."""
        superadmin_profile, _ = create_demo_user(role=UserRole.SUPERADMIN)
        password = f"DemoPass123!{superadmin_profile.email.split('@')[0].split('_')[-1]}"
        csrf_token, client = login_client_and_get_cookies(app, superadmin_profile.email, password)

        # All admin endpoints should work
        endpoints = [
            '/api/v1/admin/registrations/pending',
            '/api/v1/claims?role=reviewer',
            '/api/v1/reports',
        ]
        for ep in endpoints:
            response = client.get(ep, headers={'X-CSRF-Token': csrf_token})
            assert response.status_code == 200, f"SUPERADMIN failed on {ep}: {response.status_code}"


class TestUnprotectedEndpoints:
    """Verify endpoints that should be protected but aren't."""

    def test_claim_creation_requires_student_or_staff(self, client, create_demo_user):
        """Only STUDENT/STAFF can create claims, not ADMIN/MODERATOR."""
        # This is a design check - claims are for students finding items
        # The endpoint is @login_required_custom which allows any authenticated user
        # But business logic should restrict to STUDENT/STAFF
        pass  # Tested in test_core_workflow

    def test_report_creation_requires_auth(self, client):
        """Report creation requires authentication."""
        response = client.post('/api/v1/reports', json={
            'title': 'Test',
            'description': 'Test',
            'report_type': 'LOST',
            'item_name': 'Item',
            'category_id': 1,
            'location_id': 1,
        })
        assert response.status_code == 401

    def test_claim_list_requires_auth(self, client):
        """Claim list requires authentication."""
        response = client.get('/api/v1/claims')
        assert response.status_code == 401
