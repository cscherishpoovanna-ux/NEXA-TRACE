#!/usr/bin/env python3
"""
Rebuild development database from current migrations.

This script:
1. Refuses to run on non-SQLite URLs
2. Requires --yes flag to proceed
3. Creates backup of nexa_trace.db if no backup exists
4. Deletes the old database file
5. Runs Alembic migration programmatically
6. Seeds data using existing seed functions

Usage:
    python scripts/rebuild_dev_db.py --yes
"""

import argparse
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

# Add the app directory to the path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app, db as _db
from app.models.institution import InstitutionSettings
from flask_migrate import upgrade


def get_database_path():
    """Get the database path from Flask config."""
    app = create_app("development")
    return app.config.get("SQLALCHEMY_DATABASE_URI", "")


def is_sqlite_url(url: str) -> bool:
    """Check if the URL is a file-backed SQLite database URL."""
    return url.startswith("sqlite:///") and not url.endswith(":memory:")


def find_db_file(url: str) -> Path:
    """Extract the database file path from SQLite URL."""
    if url.startswith("sqlite:///"):
        return Path(url[10:])  # Remove 'sqlite:///' prefix
    return Path(url)


def main():
    parser = argparse.ArgumentParser(
        description="Rebuild development database from migrations"
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Confirm destruction of existing database",
    )
    args = parser.parse_args()

    # Get database path
    db_url = get_database_path()
    if not is_sqlite_url(db_url):
        print("ERROR: This script only works with SQLite databases.")
        print("Set DATABASE_URL to a file-backed SQLite URL before rebuilding.")
        sys.exit(1)

    db_path = find_db_file(db_url)

    # Require --yes flag
    if not args.yes:
        print("ERROR: This script will delete the existing database.")
        print("Usage: python scripts/rebuild_dev_db.py --yes")
        sys.exit(1)

    backup_path = None
    if db_path.exists():
        backup_dir = db_path.parent / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        backup_path = backup_dir / (
            f"{db_path.stem}_backup_{datetime.now():%Y%m%d_%H%M%S}{db_path.suffix}"
        )
        print("Creating database backup...")
        shutil.copy2(db_path, backup_path)
        print(f"Backup created at: {backup_path}")
        print(f"Deleting old database at {db_path}...")
        db_path.unlink()
    else:
        print(f"No existing database at {db_path}; creating it from migrations.")

    db_path.parent.mkdir(parents=True, exist_ok=True)
    app = create_app("development")
    with app.app_context():
        print("Running Alembic migrations...")
        upgrade()

        # Seed data
        print("Seeding data...")
        from seed_data import seed_categories, seed_buildings, seed_locations, seed_matching_config

        _db.session.begin()
        try:
            seed_categories()
            seed_buildings()
            seed_locations()
            seed_matching_config()

            # Seed institution settings
            from seed_institution_settings import DEPARTMENTS
            import json

            settings = InstitutionSettings(
                name="Kit Patel Engineering College",
                short_name="KPEC",
                usn_pattern=r"^[45]KM\d{2}AI\d{3}$",
                affiliation="Visvesvaraya Technological University",
                departments=json.dumps(DEPARTMENTS),
                is_active=True,
                is_demo=True,
            )
            _db.session.add(settings)

            _db.session.commit()
            print("Database rebuilt and seeded successfully!")
        except Exception:
            _db.session.rollback()
            raise

    print(f"Database rebuilt at {db_path}")
    if backup_path:
        print(f"Backup preserved at {backup_path}")


if __name__ == "__main__":
    main()