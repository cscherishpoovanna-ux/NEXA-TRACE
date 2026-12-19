"""
tests/test_reference_data.py
Tests for reference data endpoints (categories, buildings, locations).
Verifies that active rows are returned correctly and inactive rows are filtered out.
"""

import glob
import re

import pytest
from sqlalchemy import text

from app.models.category import Category
from app.models.location import Building, Location
from app.utils.reference_seed import seed_reference_rows


@pytest.fixture
def seeded_data(db):
    """Seed test data: 2 active categories, 1 inactive category, 1 building, 2 locations (1 inactive)."""
    categories = [
        Category(name="Test Category 1", slug="test-cat-1", display_order=1, is_active=True, is_demo=True),
        Category(name="Test Category 2", slug="test-cat-2", display_order=2, is_active=True, is_demo=True),
        Category(name="Inactive Category", slug="inactive-cat", display_order=3, is_active=False, is_demo=True),
    ]
    for cat in categories:
        db.session.add(cat)

    building = Building(name="Test Building", code="TB", is_active=True, is_demo=True)
    db.session.add(building)
    db.session.flush()

    locations = [
        Location(name="Active Location", building_id=building.id, floor="G", is_active=True, is_demo=True),
        Location(name="Inactive Location", building_id=building.id, floor="1", is_active=False, is_demo=True),
    ]
    for loc in locations:
        db.session.add(loc)

    db.session.commit()
    return {"categories": categories, "building": building, "locations": locations}


def test_get_categories_returns_only_active(client, seeded_data):
    """Test that /api/v1/categories returns only active categories."""
    response = client.get("/api/v1/categories")
    assert response.status_code == 200
    data = response.json
    assert isinstance(data, list)
    assert len(data) == 2

    names = [item["name"] for item in data]
    assert "Test Category 1" in names
    assert "Test Category 2" in names
    assert "Inactive Category" not in names

    for item in data:
        assert "id" in item
        assert "name" in item
        assert "slug" in item
        assert "icon" in item
        assert "color" in item
        assert "description" in item


def test_get_buildings_returns_only_active(client, seeded_data):
    """Test that /api/v1/buildings returns only active buildings."""
    response = client.get("/api/v1/buildings")
    assert response.status_code == 200
    data = response.json
    assert isinstance(data, list)
    assert len(data) == 1
    assert data[0]["name"] == "Test Building"
    assert data[0]["code"] == "TB"

    for item in data:
        assert "id" in item
        assert "name" in item
        assert "code" in item
        assert "description" in item
        assert "color" in item


def test_get_locations_returns_only_active(client, seeded_data):
    """Test that /api/v1/locations returns only active locations."""
    response = client.get("/api/v1/locations")
    assert response.status_code == 200
    data = response.json
    assert isinstance(data, list)
    assert len(data) == 1
    assert data[0]["name"] == "Active Location"
    assert data[0]["floor"] == "G"
    assert data[0]["building"]["name"] == "Test Building"

    for item in data:
        assert "id" in item
        assert "name" in item
        assert "floor" in item
        assert "color" in item
        assert "building" in item


def test_reference_seed_skips_missing_optional_columns_and_duplicates(db):
    db.session.execute(text(
        "CREATE TABLE minimal_reference_seed (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE)"
    ))
    row = {"name": "Main Building", "color": "#ffffff", "display_order": 1}

    assert seed_reference_rows(db.session, "minimal_reference_seed", [row], ("name",)) == 1
    assert seed_reference_rows(db.session, "minimal_reference_seed", [row], ("name",)) == 0
    assert db.session.execute(
        text("SELECT name FROM minimal_reference_seed")
    ).scalar_one() == "Main Building"


def test_identity_comparison_in_sqlalchemy_filters(db):
    r"""
    Regression test: scan all Python files for identity comparisons
    in SQLAlchemy filter/filter_by/where clauses.
    Pattern: .(filter|filter_by|where)(...)(A-Z word.word is (not) true/false/none)
    """
    pattern = re.compile(
        r'\.(filter|filter_by|where)\s*\([^)]*[A-Z]\w+\.\w+\s+is\s+(not\s+)?(True|False|None)'
    )

    python_files = glob.glob("app/**/*.py", recursive=True)
    violations = []

    for filepath in python_files:
        with open(filepath) as f:
            for line_num, line in enumerate(f, 1):
                if pattern.search(line):
                    violations.append(f"{filepath}:{line_num}: {line.strip()}")

    assert len(violations) == 0, (
        "Found identity comparisons in SQLAlchemy filters. "
        "Use .is_(True)/.is_(False)/.is_(None) instead.\n" +
        "\n".join(violations)
    )
