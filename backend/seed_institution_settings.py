#!/usr/bin/env python3
"""
Seed script for institution settings.
Creates the initial institution_settings record with the 7 confirmed departments.

Usage:
    python seed_institution_settings.py
"""

import json
import os
import sys

# Add the app directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from app import db as _db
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


def seed_institution_settings():
    """Seed the institution settings with initial data."""
    app = create_app("development")

    with app.app_context():
        print("=" * 60)
        print("Seeding institution settings...")
        print("=" * 60)

        # Create tables if they don't exist
        _db.create_all()

        # Check if settings already exist
        existing = InstitutionSettings.query.first()
        if existing:
            print("Institution settings already exist, updating departments...")
            existing.departments = json.dumps(DEPARTMENTS)
            _db.session.commit()
            print(f"Updated institution settings (id={existing.id})")
            return

        # Create new settings record
        settings = InstitutionSettings(
            name="Kit Patel Engineering College",
            short_name="KPEC",
            usn_pattern="^[45]KM\\d{2}AI\\d{3}$",
            affiliation="Visvesvaraya Technological University",
            departments=json.dumps(DEPARTMENTS),
            is_active=True,
            is_demo=True,  # Mark as synthetic seed data
        )

        _db.session.add(settings)
        _db.session.commit()

        print(f"Seeded institution settings (id={settings.id})")
        print(f"Departments: {DEPARTMENTS}")

        print("=" * 60)
        print("Institution settings seeding complete!")
        print("=" * 60)


if __name__ == "__main__":
    seed_institution_settings()
