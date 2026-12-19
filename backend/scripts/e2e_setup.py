#!/usr/bin/env python3
"""
E2E Test Database Setup Script.

Creates or recreates ONLY the e2e.db SQLite database file with clean state
for isolated End-to-End testing.

Usage:
    python scripts/e2e_setup.py [--db <path>]

Environment Variables:
    E2E_ADMIN_EMAIL - Email for the E2E admin user (default: admin@nexatrace.test)
    E2E_ADMIN_PASSWORD - Password for the E2E admin user (default: DemoPass123!)
    E2E_STUDENT_A_PASSWORD - Password for Student A (default: StudentA123!)
    E2E_STUDENT_B_PASSWORD - Password for Student B (default: StudentB123!)
    E2E_DB_PATH - Override database path (default: backend/instance/e2e.db)
"""

import argparse
import os
import sys
import json
from datetime import datetime, timezone

# Add the app directory to the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db as _db
from app.models.user import UserRole, UserProfile
from app.models.auth import AuthUser, MFAStatus
from app.models.category import Category
from app.models.location import Building, Location
from app.models.matching import MatchingConfigVersion
from app.models.institution import InstitutionSettings


DEPARTMENTS = [
    "CSE",
    "AI&ML",
    "CSE(DS)",
    "ELECTRONICS AND COMMUNICATION",
    "AERONAUTICAL",
    "MECHANICAL",
    "MBA"
]

CATEGORIES_DATA = [
    {
        "name": "Electronics",
        "slug": "electronics",
        "description": "Electronic devices like phones, laptops, tablets, and accessories",
        "icon": "📱",
        "color": "#3B82F6",
        "display_order": 1,
    },
    {
        "name": "Books",
        "slug": "books",
        "description": "Textbooks, novels, magazines, and other printed materials",
        "icon": "📚",
        "color": "#8B5CF6",
        "display_order": 2,
    },
    {
        "name": "ID Cards",
        "slug": "id-cards",
        "description": "Student IDs, library cards, access cards, and other identification",
        "icon": "🪪",
        "color": "#F59E0B",
        "display_order": 3,
    },
]

BUILDINGS_DATA = [
    {"name": "Main Building", "code": "MB", "description": "Main academic building", "color": "#60A5FA"},
    {"name": "Engineering Block", "code": "EB", "description": "Engineering faculty building", "color": "#FACC15"},
    {"name": "Library", "code": "LIB", "description": "Central library building", "color": "#A78BFA"},
]

LOCATIONS_DATA = [
    {"building_code": "MB", "name": "Ground Floor Lobby", "floor": "G", "description": "Main entrance area", "color": "#CBD5E1"},
    {"building_code": "MB", "name": "Lecture Hall 1", "floor": "1", "description": "First floor lecture hall", "color": "#93C5FD"},
    {"building_code": "LIB", "name": "Reference Section", "floor": "1", "description": "First floor reference", "color": "#C4B5FD"},
]


def get_default_db_path():
    """Get the default database path (backend/instance/e2e.db)."""
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(backend_dir, 'instance', 'e2e.db')


def validate_db_path(db_path):
    """Validate the database path - must not end with nexa_trace.db."""
    if db_path.endswith('nexa_trace.db'):
        print("ERROR: nexa_trace.db is not allowed. Use e2e.db or demo.db instead.", file=sys.stderr)
        sys.exit(1)


def seed_categories():
    """Seed item categories."""
    for cat_data in CATEGORIES_DATA:
        existing = Category.query.filter_by(slug=cat_data["slug"]).first()
        if existing:
            continue

        category = Category(
            name=cat_data["name"],
            slug=cat_data["slug"],
            description=cat_data["description"],
            icon=cat_data["icon"],
            color=cat_data.get("color"),
            display_order=cat_data["display_order"],
            is_demo=True,
        )
        _db.session.add(category)

    print(f"Seeded {len(CATEGORIES_DATA)} categories")


def seed_buildings():
    """Seed buildings."""
    for bldg_data in BUILDINGS_DATA:
        existing = Building.query.filter_by(code=bldg_data["code"]).first()
        if existing:
            continue

        building = Building(
            name=bldg_data["name"],
            code=bldg_data["code"],
            description=bldg_data["description"],
            color=bldg_data.get("color"),
            is_demo=True,
        )
        _db.session.add(building)

    print(f"Seeded {len(BUILDINGS_DATA)} buildings")


def seed_locations():
    """Seed locations within buildings."""
    for loc_data in LOCATIONS_DATA:
        building = Building.query.filter_by(code=loc_data["building_code"]).first()
        if not building:
            continue

        existing = Location.query.filter_by(building_id=building.id, name=loc_data["name"]).first()
        if existing:
            continue

        location = Location(
            building_id=building.id,
            name=loc_data["name"],
            floor=loc_data["floor"],
            description=loc_data["description"],
            color=loc_data.get("color"),
            is_demo=True,
        )
        _db.session.add(location)

    print(f"Seeded {len(LOCATIONS_DATA)} locations")


def seed_institution_settings():
    """Seed institution settings."""
    existing = InstitutionSettings.query.first()
    if existing:
        return

    settings = InstitutionSettings(
        name="Kit Patel Engineering College",
        short_name="KPEC",
        usn_pattern="^[45]KM\\d{2}AI\\d{3}$",
        affiliation="Visvesvaraya Technological University",
        departments=json.dumps(DEPARTMENTS),
        is_active=True,
        is_demo=True,
    )
    _db.session.add(settings)

    print("Seeded institution settings")


def seed_matching_config():
    """Seed the active matching configuration."""
    existing = MatchingConfigVersion.query.filter_by(is_active=True).first()
    if existing:
        return

    config = MatchingConfigVersion(
        version_name="v1.0 - Default Configuration",
        is_active=True,
        weight_name=25.0,
        weight_description=25.0,
        weight_category=15.0,
        weight_location=15.0,
        weight_color=10.0,
        weight_brand=10.0,
        threshold_auto_approve=85.0,
        threshold_review=65.0,
        threshold_hidden=40.0,
        is_demo=True,
        notes="Default matching configuration weights and thresholds for NEXA-TRACE E2E tests",
    )
    _db.session.add(config)

    print(f"Seeded matching configuration (id={config.id})")


def upsert_e2e_user(email, display_name, role, password):
    """Create or update an E2E user with the specified role and password."""
    profile = UserProfile.query.filter_by(email=email).first()

    if profile:
        print(f"User '{email}' already exists - updating password and status...")
        # Reset password
        auth_user = AuthUser.query.filter_by(profile_id=profile.id).first()
        if auth_user:
            auth_user.set_password(password)
            auth_user.mfa_status = MFAStatus.DISABLED
            auth_user.failed_login_attempts = 0
            auth_user.account_locked_until = None
            _db.session.add(auth_user)

        # Update profile status
        profile.is_active = True
        profile.registration_approved = True
        profile.mfa_status = MFAStatus.DISABLED
        _db.session.add(profile)
    else:
        profile = UserProfile(
            email=email,
            display_name=display_name,
            role=role,
            is_demo=True,
            registration_approved=True,
            is_active=True,
        )
        _db.session.add(profile)
        _db.session.flush()

        auth_user = AuthUser(
            profile_id=profile.id,
            mfa_status=MFAStatus.DISABLED,
        )
        auth_user.set_password(password)
        _db.session.add(auth_user)

    _db.session.commit()
    print(f"E2E user ready: {email} ({role.value})")
    return profile


def main():
    """Main setup function for E2E isolated database."""
    parser = argparse.ArgumentParser(description='E2E Test Database Setup')
    parser.add_argument('--db', dest='db_path', metavar='<path>',
                        help='Database path (default: backend/instance/e2e.db)')
    args = parser.parse_args()

    # Get credentials from environment (matching frontend/e2e/config.ts defaults)
    admin_email = os.environ.get('E2E_ADMIN_EMAIL', 'admin@nexatrace.test')
    admin_password = os.environ.get('E2E_ADMIN_PASSWORD', 'DemoPass123!')
    student_a_password = os.environ.get('E2E_STUDENT_A_PASSWORD', 'StudentA123!')
    student_b_password = os.environ.get('E2E_STUDENT_B_PASSWORD', 'StudentB123!')

    # Determine database path
    if args.db_path:
        db_path = args.db_path
    else:
        db_path = os.environ.get('E2E_DB_PATH') or get_default_db_path()

    # Validate path
    validate_db_path(db_path)

    # Convert to absolute path with forward slashes
    db_path = os.path.abspath(db_path)
    db_url = 'sqlite:///' + db_path.replace('\\', '/')

    print("=" * 60)
    print("NEXA-TRACE E2E Database Setup")
    print("=" * 60)
    print(f"Database path: {db_path}")

    # Ensure instance directory exists
    instance_dir = os.path.dirname(db_path)
    os.makedirs(instance_dir, exist_ok=True)

    # Delete existing database if it exists - FAIL if deletion fails
    if os.path.exists(db_path):
        print(f"Removing existing database: {db_path}")
        try:
            os.remove(db_path)
            print("Database removed successfully.")
        except PermissionError as e:
            print(f"ERROR: Could not delete existing database: {db_path}", file=sys.stderr)
            print(f"Details: {e}", file=sys.stderr)
            print("The database file is locked. Close any processes using it and try again.", file=sys.stderr)
            sys.exit(1)

    os.environ['DATABASE_URL'] = db_url
    os.environ['FLASK_ENV'] = 'development'
    os.environ['MFA_ENABLED'] = 'false'
    os.environ['RATE_LIMIT_ENABLED'] = 'false'

    app = create_app("development")

    with app.app_context():
        print("\nCreating database tables...")
        _db.create_all()

        print("\nSeeding E2E test data...")
        print("-" * 40)

        seed_categories()
        seed_buildings()
        seed_locations()
        seed_institution_settings()
        seed_matching_config()

        print("\nCreating E2E test users (upsert)...")
        upsert_e2e_user(admin_email, "E2E Admin", UserRole.SUPERADMIN, admin_password)
        upsert_e2e_user("student_a@test.com", "Student A", UserRole.STUDENT, student_a_password)
        upsert_e2e_user("student_b@test.com", "Student B", UserRole.STUDENT, student_b_password)

    print("\n" + "=" * 60)
    print("E2E Database Setup Complete!")
    print("=" * 60)
    print(f"\nDatabase: {db_path}")
    print(f"Admin Email: {admin_email}")
    print(f"Student A: student_a@test.com")
    print(f"Student B: student_b@test.com")
    print(f"\nDatabase is ready for E2E tests.")


if __name__ == "__main__":
    main()