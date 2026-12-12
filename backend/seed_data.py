#!/usr/bin/env python3
"""
Seed script for synthetic demo data.
Creates 12 categories with placeholder locations and ONE synthetic admin user.

Usage:
    python seed_data.py

Environment Variables:
    BOOTSTRAP_SUPERADMIN_PASSWORD - Password for the synthetic admin (required)
    BOOTSTRAP_SUPERADMIN_EMAIL - Email for the synthetic admin (optional, defaults to admin@kit.edu.in)
"""

import os
import sys
import secrets

# Add the app directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db as _db
from app.models.user import UserRole, UserProfile
from app.models.auth import AuthUser, MFAStatus
from app.models.category import Category
from app.models.location import Building, Location
from app.models.matching import MatchingConfigVersion


def seed_categories():
    """Seed 12 standard item categories."""
    categories_data = [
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
        {
            "name": "Accessories",
            "slug": "accessories",
            "description": "Bags, keys, wallets, watches, and small personal items",
            "icon": "🎒",
            "color": "#10B981",
            "display_order": 4,
        },
        {
            "name": "Jewelry",
            "slug": "jewelry",
            "description": "Rings, necklaces, earrings, watches, and other jewelry",
            "icon": "💍",
            "color": "#EC4899",
            "display_order": 5,
        },
        {
            "name": "Documents",
            "slug": "documents",
            "description": "Letters, receipts, notes, and other important papers",
            "icon": "📄",
            "color": "#6366F1",
            "display_order": 6,
        },
        {
            "name": "Clothing",
            "slug": "clothing",
            "description": "Shirts, pants, shoes, jackets, and other apparel",
            "icon": "👕",
            "color": "#EF4444",
            "display_order": 7,
        },
        {
            "name": "Sports Equipment",
            "slug": "sports",
            "description": "Balls, bats, rackets, gym equipment, and athletic gear",
            "icon": "🏃",
            "color": "#F97316",
            "display_order": 8,
        },
        {
            "name": "Medical Items",
            "slug": "medical",
            "description": "Prescription bottles, medical devices, first aid supplies",
            "icon": "💊",
            "color": "#84CC16",
            "display_order": 9,
        },
        {
            "name": "Stationery",
            "slug": "stationery",
            "description": "Pens, pencils, notebooks, erasers, and office supplies",
            "icon": "✏️",
            "color": "#14B8A6",
            "display_order": 10,
        },
        {
            "name": "Food Items",
            "slug": "food",
            "description": "Non-perishable food items like snacks, bottles, containers",
            "icon": "🍎",
            "color": "#FFD43B",
            "display_order": 11,
        },
        {
            "name": "Other",
            "slug": "other",
            "description": "Items that don't fit into other categories",
            "icon": "❓",
            "color": "#9CA3AF",
            "display_order": 12,
        },
    ]

    for cat_data in categories_data:
        # Check if category already exists
        existing = Category.query.filter_by(slug=cat_data["slug"]).first()
        if existing:
            # Update color if it's None
            if not existing.color:
                existing.color = cat_data.get("color")
                print(f"Updated color for category '{cat_data['name']}'")
            else:
                print(f"Category '{cat_data['name']}' already exists with color, skipping...")
            continue

        category = Category(
            name=cat_data["name"],
            slug=cat_data["slug"],
            description=cat_data["description"],
            icon=cat_data["icon"],
            color=cat_data.get("color"),
            display_order=cat_data["display_order"],
            is_demo=True,  # Mark as synthetic seed data
        )
        _db.session.add(category)

    print(f"Seeded {len(categories_data)} categories")


def seed_buildings():
    """Seed placeholder buildings."""
    buildings_data = [
        {"name": "Main Building", "code": "MB", "description": "Main academic building", "color": "#60A5FA"},
        {"name": "Engineering Block", "code": "EB", "description": "Engineering faculty building", "color": "#FACC15"},
        {"name": "Library", "code": "LIB", "description": "Central library building", "color": "#A78BFA"},
        {"name": "Student Center", "code": "SC", "description": "Student activities center", "color": "#F472B6"},
        {"name": "Admin Block", "code": "AB", "description": "Administrative offices", "color": "#67E8F9"},
        {"name": "Science Complex", "code": "SCI", "description": "Science and research facilities", "color": "#4ADE80"},
    ]

    for bldg_data in buildings_data:
        existing = Building.query.filter_by(code=bldg_data["code"]).first()
        if existing:
            if not existing.color:
                existing.color = bldg_data.get("color")
                print(f"Updated color for building '{bldg_data['name']}'")
            else:
                print(f"Building '{bldg_data['name']}' already exists with color, skipping...")
            continue

        building = Building(
            name=bldg_data["name"],
            code=bldg_data["code"],
            description=bldg_data["description"],
            color=bldg_data.get("color"),
            is_demo=True,
        )
        _db.session.add(building)

    print(f"Seeded {len(buildings_data)} buildings")


def seed_locations():
    """Seed placeholder locations within buildings."""
    locations_data = [
        # Main Building locations
        {"building_code": "MB", "name": "Ground Floor Lobby", "floor": "G", "description": "Main entrance area", "color": "#CBD5E1"},
        {"building_code": "MB", "name": "Lecture Hall 1", "floor": "1", "description": "First floor lecture hall", "color": "#93C5FD"},
        {"building_code": "MB", "name": "Lecture Hall 2", "floor": "1", "description": "First floor lecture hall", "color": "#93C5FD"},
        {"building_code": "MB", "name": "Lab Block A", "floor": "2", "description": "Second floor laboratory", "color": "#BFDBFE"},
        {"building_code": "MB", "name": "Exam Hall", "floor": "3", "description": "Third floor exam hall", "color": "#BFDBFE"},
        # Engineering Block locations
        {"building_code": "EB", "name": "Workshop Area", "floor": "G", "description": "Ground floor workshop", "color": "#FDE68A"},
        {"building_code": "EB", "name": "Server Room", "floor": "B1", "description": "Basement server room", "color": "#FCD34D"},
        # Library locations
        {"building_code": "LIB", "name": "Reference Section", "floor": "1", "description": "First floor reference", "color": "#C4B5FD"},
        {"building_code": "LIB", "name": "Periodicals Floor", "floor": "2", "description": "Second floor periodicals", "color": "#DDD6FE"},
        {"building_code": "LIB", "name": "Study Carrels", "floor": "G", "description": "Ground floor study area", "color": "#C4B5FD"},
        # Student Center
        {"building_code": "SC", "name": "Cafeteria", "floor": "G", "description": "Ground floor cafeteria", "color": "#FBA4AE"},
        {"building_code": "SC", "name": "Cafeteria Exit Corridor", "floor": "G", "description": "Exit passage from cafeteria", "color": "#FDA4A8"},
    ]

    for loc_data in locations_data:
        building = Building.query.filter_by(code=loc_data["building_code"]).first()
        if not building:
            print(f"Warning: Building with code '{loc_data['building_code']}' not found, skipping location")
            continue

        existing = Location.query.filter_by(building_id=building.id, name=loc_data["name"]).first()
        if existing:
            if not existing.color:
                existing.color = loc_data.get("color")
                print(f"Updated color for location '{loc_data['name']}'")
            else:
                print(f"Location '{loc_data['name']}' already exists with color, skipping...")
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

    print(f"Seeded {len(locations_data)} locations")


def validate_superadmin_email():
    """Validate BOOTSTRAP_SUPERADMIN_EMAIL environment variable."""
    import re

    email = os.environ.get("BOOTSTRAP_SUPERADMIN_EMAIL")

    if not email:
        print("ERROR: BOOTSTRAP_SUPERADMIN_EMAIL is not set")
        sys.exit(1)

    if email == "CHANGE_ME":
        print("ERROR: BOOTSTRAP_SUPERADMIN_EMAIL must not be 'CHANGE_ME'")
        sys.exit(1)

    # Basic email validation
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(email_pattern, email):
        print(f"ERROR: '{email}' is not a valid email address")
        sys.exit(1)

    return email


def seed_matching_config():
    """Seed the default matching configuration."""
    # Check if an active config already exists
    existing = MatchingConfigVersion.query.filter_by(is_active=True).first()
    if existing:
        print(f"Active matching config already exists (id={existing.id}), skipping...")
        return existing

    # Create new active config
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
        notes="Default matching configuration weights and thresholds for NEXA-TRACE",
    )
    _db.session.add(config)

    print(f"Seeded matching configuration (id={config.id})")
    return config


def seed_synthetic_admin():
    """Create ONE synthetic admin user."""
    admin_email = validate_superadmin_email()

    # Check if admin already exists
    existing = UserProfile.query.filter_by(email=admin_email).first()
    if existing:
        print(f"Admin user '{admin_email}' already exists, skipping...")
        return existing

    admin_password = os.environ.get("BOOTSTRAP_SUPERADMIN_PASSWORD") or os.environ.get("ADMIN_PASSWORD")
    if not admin_password or admin_password == "<CHANGE_ME_strong_password>":
        print("ERROR: Set a non-placeholder BOOTSTRAP_SUPERADMIN_PASSWORD to create the admin.")
        return None

    if len(admin_password) < 8:
        print("ERROR: BOOTSTRAP_SUPERADMIN_PASSWORD must be at least 8 characters")
        return None

    # Create the synthetic admin
    profile = UserProfile(
        email=admin_email,
        display_name="Synthetic Admin",
        role=UserRole.SUPERADMIN,
        is_demo=True,  # Mark as synthetic seed data
        registration_approved=True,  # Pre-approved for immediate use
        is_active=True,
    )
    _db.session.add(profile)
    _db.session.flush()  # Get the ID before creating auth_user

    # Create auth user with password
    auth_user = AuthUser(
        profile_id=profile.id,
        mfa_status=MFAStatus.DISABLED,
    )
    auth_user.set_password(admin_password)
    _db.session.add(auth_user)

    _db.session.commit()

    print(f"Created synthetic admin: {admin_email}")
    return profile


def main():
    """Main seeding function."""
    app = create_app("development")

    with app.app_context():
        print("=" * 60)
        print("Seeding synthetic demo data...")
        print("=" * 60)

        # Create tables if they don't exist
        _db.create_all()

        # Seed data in order
        seed_categories()
        seed_buildings()
        seed_locations()
        seed_matching_config()
        admin = seed_synthetic_admin()
        if not admin:
            _db.session.rollback()
            raise SystemExit(1)

        _db.session.commit()

        print("=" * 60)
        print("Seeding complete!")
        print("=" * 60)

        if admin:
            print("\nSynthetic admin account:")
            print(f"  Email: {admin.email}")
            print("  Password: use the value configured by BOOTSTRAP_SUPERADMIN_PASSWORD")


if __name__ == "__main__":
    main()