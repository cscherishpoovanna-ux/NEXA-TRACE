"""
tests/conftest.py
Shared pytest fixtures for the backend test suite.
"""

import uuid

import pytest

from app import create_app
from app import db as _db
from app.models.auth import AuthUser, MFAStatus
from app.models.user import UserProfile, UserRole

# Constant test password for admin users
ADMIN_TEST_PASSWORD = "AdminPass123!"

# USN counter for unique valid USNs
_usn_counter = 500


def unique_usn():
    """Generate a unique valid USN in Karnataka format: AL12A12B### (### = 3 digits)."""
    global _usn_counter
    usn = f"AL12A12B{_usn_counter:03d}"
    _usn_counter += 1
    return usn


@pytest.fixture(scope="function")
def app():
    """Create a testing Flask app (SQLite in-memory, no MySQL needed).

    Function-scoped to prevent session data leakage between tests.
    Flask-Login caches user on `g` during app_context, which persists with
    session scope and causes logins to leak between tests.
    """
    from app.api.v1.auth import limiter

    _app = create_app("testing")

    # Fix: Clear Flask-Login's cached user on each request to prevent
    # cross-user session leakage when multiple test clients run in same thread.
    from flask import g

    @_app.before_request
    def _reset_login_cache():
        g.pop("_login_user", None)

    with _app.app_context():
        _db.create_all()
        yield _app
        # Reset rate limiter state to ensure clean isolation for other tests
        # Only reset if the limiter has been initialized with an app
        if limiter.initialized:
            limiter.reset()
        _db.drop_all()


@pytest.fixture()
def client(app):
    """Test client bound to the testing app."""
    return app.test_client()


@pytest.fixture()
def db(app):
    """Yield the db extension; rolls back after each test."""
    yield _db
    _db.session.rollback()


@pytest.fixture()
def admin_user(db):
    """Create an admin user for testing.

    Use this fixture when tests need an admin user.
    Returns tuple: (profile, auth_user)
    """
    unique_id = uuid.uuid4().hex[:8]
    email = f"admin_{unique_id}@test.kit.edu.in"

    profile = UserProfile(
        email=email,
        display_name=f"Admin {unique_id}",
        role=UserRole.ADMIN,
        is_demo=True,
        registration_approved=True,
    )
    db.session.add(profile)
    db.session.flush()

    auth_user = AuthUser(
        profile_id=profile.id,
        mfa_status=MFAStatus.DISABLED,
    )
    auth_user.set_password(ADMIN_TEST_PASSWORD)
    auth_user.generate_session()
    db.session.add(auth_user)
    db.session.commit()

    return profile, auth_user


@pytest.fixture()
def superadmin_user(db):
    """Create a superadmin user for testing."""
    unique_id = uuid.uuid4().hex[:8]
    email = f"superadmin_{unique_id}@test.kit.edu.in"

    profile = UserProfile(
        email=email,
        display_name=f"SuperAdmin {unique_id}",
        role=UserRole.SUPERADMIN,
        is_demo=True,
        registration_approved=True,
    )
    db.session.add(profile)
    db.session.flush()

    auth_user = AuthUser(
        profile_id=profile.id,
        mfa_status=MFAStatus.DISABLED,
    )
    auth_user.set_password(ADMIN_TEST_PASSWORD)
    auth_user.generate_session()
    db.session.add(auth_user)
    db.session.commit()

    return profile, auth_user


@pytest.fixture()
def create_demo_user(db):
    """Factory fixture to create demo users with specified role.

    Usage:
        profile, auth_user = create_demo_user(db, role=UserRole.ADMIN)
    """
    def _create_user(**kwargs):
        role = kwargs.get("role", UserRole.STUDENT)
        unique_id = uuid.uuid4().hex[:8]
        email = kwargs.get("email", f"user_{unique_id}@test.kit.edu.in")
        display_name = kwargs.get("display_name", f"User {unique_id}")
        usn = kwargs.get("usn")
        is_admin = kwargs.get("is_admin", False)

        profile = UserProfile(
            email=email,
            display_name=display_name,
            role=role,
            usn=usn,
            department=kwargs.get("department"),
            is_demo=kwargs.get("is_demo", True),
            registration_approved=kwargs.get("registration_approved", True),  # Pre-approved for testing
        )
        db.session.add(profile)
        db.session.flush()

        auth_user = AuthUser(
            profile_id=profile.id,
            mfa_status=MFAStatus.DISABLED,
        )
        auth_user.set_password(kwargs.get("password", f"DemoPass123!{unique_id}"))
        auth_user.generate_session()
        db.session.add(auth_user)
        db.session.commit()

        return profile, auth_user

    return _create_user


@pytest.fixture(scope="function")
def client_with_mfa_enabled(app):
    """Create a test client with MFA_ENABLED set to True.

    This fixture enables MFA enforcement for the admin route tests.
    Use this fixture when testing MFA-related functionality.
    """
    with app.app_context():
        app.config["MFA_ENABLED"] = True
        yield app.test_client()
