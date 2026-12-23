#!/usr/bin/env python3
"""Reset admin passwords for development/testing purposes.

SECURITY REQUIREMENTS:
- RESET_ADMIN_PASSWORD environment variable is REQUIRED
- Script ONLY runs against development or test databases (never production)
- Password is never printed or logged
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from app import db as _db
from app.models.auth import AuthUser
from app.models.user import UserProfile


def is_development_or_test_database(app):
    """Verify the database is development or test (not production)."""
    config_name = app.config.get('ENV', 'development')
    database_uri = app.config.get('SQLALCHEMY_DATABASE_URI', '')

    # Check if explicitly set to production
    if config_name == 'production':
        return False

    # Check for production database indicators in URI
    prod_indicators = ['prod', 'production', 'live', 'main', 'PRIMARY']
    db_lower = database_uri.lower()
    for indicator in prod_indicators:
        if indicator in db_lower:
            return False

    return True


def get_password_from_env():
    """Get password from environment variable, with validation."""
    password = os.environ.get('RESET_ADMIN_PASSWORD', '')
    if not password:
        print("ERROR: RESET_ADMIN_PASSWORD environment variable is not set or empty.", file=sys.stderr)
        print("This script requires this variable to be set to specify the new password.", file=sys.stderr)
        return None
    return password


def reset_passwords():
    password = get_password_from_env()
    if password is None:
        sys.exit(1)

    app = create_app("development")

    # SECURITY CHECK: Only allow in development or test environment
    if not is_development_or_test_database(app):
        print("ERROR: This script can only run against development or test databases.", file=sys.stderr)
        print("Production databases are protected from automated password resets.", file=sys.stderr)
        sys.exit(1)

    with app.app_context():
        print("Resetting admin passwords...")

        admin_emails = ['admin@nexatrace.test', 'admin@kit.edu.in']

        for email in admin_emails:
            profile = UserProfile.query.filter_by(email=email).first()
            if profile:
                auth_user = AuthUser.query.filter_by(profile_id=profile.id).first()
                if auth_user:
                    # Password is handled securely by set_password which uses Argon2id
                    auth_user.set_password(password)
                    # Reset failed login attempts and unlock account
                    auth_user.failed_login_attempts = 0
                    auth_user.account_locked_until = None
                    print(f"Reset password for {email}")
                else:
                    print(f"Admin {email} has no auth_user record")
            else:
                print(f"Admin {email} not found in user_profiles")

        _db.session.commit()
        print("Done!")


if __name__ == "__main__":
    reset_passwords()
