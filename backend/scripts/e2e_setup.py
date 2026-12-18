#!/usr/bin/env python3
"""
E2E Test Database Setup Script.

Creates or recreates ONLY the e2e.db SQLite database file with clean state
for isolated End-to-End testing.

Usage:
    python scripts/e2e_setup.py

Environment Variables:
    E2E_ADMIN_EMAIL - Email for the E2E admin user (required, default: admin@nexatrace.test)
    E2E_ADMIN_PASSWORD - Password for the E2E admin user (required)
"""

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
    "AERONOTICAL",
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


def get_e2e_admin_credentials():
    """Get E2E admin credentials from environment variables."""
    admin_email = os.environ.get('E2E_ADMIN_EMAIL', 'admin@nexatrace.test')
    admin_password = os.environ.get('E2E_ADMIN_PASSWORD', '')

    if not admin_password:
        print("ERROR: E2E_ADMIN_PASSWORD environment variable is not set.", file=sys.stderr)
        print("Set it with: export E2E_ADMIN_PASSWORD='YourSecurePassword123!'", file=sys.stderr)
        sys.exit(1)

    return admin_email, admin_password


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


def create_e2e_user(email, display_name, role, password):
    """Create an E2E user with the specified role."""
    existing = UserProfile.query.filter_by(email=email).first()
    if existing:
        print(f"User '{email}' already exists")
        return existing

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

    print(f"Created E2E user: {email} ({role.value})")
    return profile


def main():
    """Main setup function for E2E isolated database."""
    admin_email = os.environ.get('E2E_ADMIN_EMAIL', 'admin@nexatrace.test')
    admin_password = os.environ.get('E2E_ADMIN_PASSWORD', 'DemoPass123!')
    student_a_password = os.environ.get('E2E_STUDENT_A_PASSWORD', 'StudentA123!')
    student_b_password = os.environ.get('E2E_STUDENT_B_PASSWORD', 'StudentB123!')

    # Database path for E2E tests
    db_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'instance', 'e2e.db'
    )
    # Use absolute path with forward slashes for SQLite on Windows
    db_url = 'sqlite:///' + db_path.replace('\\', '/')

    print("=" * 60)
    print("NEXA-TRACE E2E Database Setup")
    print("=" * 60)
    print(f"Database path: {db_path}")
    print(f"Database URL: {db_url}")

    # Ensure instance directory exists
    instance_dir = os.path.dirname(db_path)
    os.makedirs(instance_dir, exist_ok=True)

    # Delete existing e2e.db if it exists
    if os.path.exists(db_path):
        os.remove(db_path)
        print(f"Deleted existing E2E database: {db_path}")
    os.environ['FLASK_ENV'] = 'development'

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

        print("\nCreating E2E test users...")
        create_e2e_user(admin_email, "E2E Admin", UserRole.SUPERADMIN, admin_password)
        create_e2e_user("student_a@test.com", "Student A", UserRole.STUDENT, student_a_password)
        create_e2e_user("student_b@test.com", "Student B", UserRole.STUDENT, student_b_password)

    print("\n" + "=" * 60)
    print("E2E Database Setup Complete!")
    print("=" * 60)
    print(f"\nDatabase: {db_path}")
    print(f"Admin Email: {admin_email}")
    print(f"Admin Password: {'*' * len(admin_password)}")
    print(f"Student A: student_a@test.com")
    print(f"Student A Password: {'*' * len(student_a_password)}")
    print(f"Student B: student_b@test.com")
    print(f"Student B Password: {'*' * len(student_b_password)}")
    print(f"\nDatabase is ready for E2E tests at: {db_path}")

    # Set DATABASE_URL for subsequent Flask app usage in the same process
    os.environ['DATABASE_URL'] = db_url


if __name__ == "__main__":
    main()