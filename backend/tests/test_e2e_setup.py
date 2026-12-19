"""
tests/test_e2e_setup.py
Self-contained tests for E2E database setup and login verification.

Creates a temporary database with all required data including categories,
buildings, locations, users, and matching configuration.
"""

import json
import os
import tempfile

import pytest

from app import create_app
from app import db as _db
from app.models.auth import AuthUser, MFAStatus
from app.models.category import Category
from app.models.institution import InstitutionSettings
from app.models.location import Building, Location
from app.models.matching import MatchingConfigVersion
from app.models.user import UserProfile, UserRole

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
    {"name": "Electronics", "slug": "electronics", "description": "Electronic devices", "icon": "📱", "color": "#3B82F6", "display_order": 1},
    {"name": "Books", "slug": "books", "description": "Textbooks, novels", "icon": "📚", "color": "#8B5CF6", "display_order": 2},
    {"name": "ID Cards", "slug": "id-cards", "description": "Student IDs", "icon": "🪪", "color": "#F59E0B", "display_order": 3},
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


@pytest.fixture(scope="module")
def temp_db_path():
    """Create a temporary database file for E2E tests."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    yield db_path
    try:
        if os.path.exists(db_path):
            os.unlink(db_path)
    except PermissionError:
        pass


@pytest.fixture(scope="module")
def e2e_app(temp_db_path):
    """Create a testing Flask app with self-contained E2E database."""
    db_url = 'sqlite:///' + temp_db_path
    os.environ['DATABASE_URL'] = db_url
    os.environ['E2E'] = '1'
    os.environ['RATE_LIMIT_ENABLED'] = 'false'
    os.environ['MFA_ENABLED'] = 'false'

    _app = create_app("development")
    with _app.app_context():
        _db.create_all()
        _seed_data()
        yield _app
        _db.session.remove()


@pytest.fixture(scope="module")
def e2e_client(e2e_app):
    """Test client bound to the E2E app."""
    return e2e_app.test_client()


def _seed_data():
    """Seed the database with all required E2E test data."""
    for cat_data in CATEGORIES_DATA:
        existing = Category.query.filter_by(slug=cat_data["slug"]).first()
        if existing:
            continue
        category = Category(
            name=cat_data["name"], slug=cat_data["slug"], description=cat_data["description"],
            icon=cat_data["icon"], color=cat_data.get("color"), display_order=cat_data["display_order"], is_demo=True
        )
        _db.session.add(category)

    for bldg_data in BUILDINGS_DATA:
        existing = Building.query.filter_by(code=bldg_data["code"]).first()
        if existing:
            continue
        building = Building(name=bldg_data["name"], code=bldg_data["code"], description=bldg_data["description"],
                           color=bldg_data.get("color"), is_demo=True)
        _db.session.add(building)

    for loc_data in LOCATIONS_DATA:
        building = Building.query.filter_by(code=loc_data["building_code"]).first()
        if not building:
            continue
        existing = Location.query.filter_by(building_id=building.id, name=loc_data["name"]).first()
        if existing:
            continue
        location = Location(building_id=building.id, name=loc_data["name"], floor=loc_data["floor"],
                           description=loc_data["description"], color=loc_data.get("color"), is_demo=True)
        _db.session.add(location)

    settings = InstitutionSettings(
        name="Kit Patel Engineering College", short_name="KPEC",
        usn_pattern="^[45]KM\\d{2}AI\\d{3}$", affiliation="VTU",
        departments=json.dumps(DEPARTMENTS), is_active=True, is_demo=True
    )
    _db.session.add(settings)

    config = MatchingConfigVersion(
        version_name="v1.0 - Default Configuration", is_active=True,
        weight_name=25.0, weight_description=25.0, weight_category=15.0,
        weight_location=15.0, weight_color=10.0, weight_brand=10.0,
        threshold_auto_approve=85.0, threshold_review=65.0, threshold_hidden=40.0, is_demo=True
    )
    _db.session.add(config)

    admin_email = os.environ.get('E2E_ADMIN_EMAIL', 'admin@nexatrace.test')
    admin_password = os.environ.get('E2E_ADMIN_PASSWORD', 'DemoPass123!')
    student_a_password = os.environ.get('E2E_STUDENT_A_PASSWORD', 'StudentA123!')
    student_b_password = os.environ.get('E2E_STUDENT_B_PASSWORD', 'StudentB123!')

    for email, name, role, pwd in [
        (admin_email, "E2E Admin", UserRole.SUPERADMIN, admin_password),
        ("student_a@test.com", "Student A", UserRole.STUDENT, student_a_password),
        ("student_b@test.com", "Student B", UserRole.STUDENT, student_b_password),
    ]:
        profile = UserProfile(email=email, display_name=name, role=role, is_demo=True,
                             registration_approved=True, is_active=True)
        _db.session.add(profile)
        _db.session.flush()
        auth_user = AuthUser(profile_id=profile.id, mfa_status=MFAStatus.DISABLED)
        auth_user.set_password(pwd)
        _db.session.add(auth_user)

    _db.session.commit()


def test_e2e_database_created(temp_db_path):
    """Verify the temporary E2E database file was created."""
    assert os.path.exists(temp_db_path), f"E2E database not found at {temp_db_path}"


def test_e2e_users_exist(e2e_app):
    """Verify that the expected E2E users were created with correct roles."""
    with e2e_app.app_context():
        admin_email = os.environ.get('E2E_ADMIN_EMAIL', 'admin@nexatrace.test')
        admin_profile = UserProfile.query.filter_by(email=admin_email).first()
        assert admin_profile is not None, "Admin user not found in E2E database"
        assert admin_profile.role == UserRole.SUPERADMIN, "Admin should have SUPERADMIN role"
        assert admin_profile.is_active
        assert admin_profile.registration_approved

        student_a = UserProfile.query.filter_by(email='student_a@test.com').first()
        assert student_a is not None, "Student A user not found in E2E database"
        assert student_a.role == UserRole.STUDENT

        student_b = UserProfile.query.filter_by(email='student_b@test.com').first()
        assert student_b is not None, "Student B user not found in E2E database"
        assert student_b.role == UserRole.STUDENT


def test_e2e_login_admin(e2e_client):
    """Verify admin user can log in with correct credentials."""
    admin_email = os.environ.get('E2E_ADMIN_EMAIL', 'admin@nexatrace.test')
    admin_password = os.environ.get('E2E_ADMIN_PASSWORD', 'DemoPass123!')

    response = e2e_client.post('/api/v1/auth/login', json={
        'email': admin_email,
        'password': admin_password
    })
    assert response.status_code == 200, f"Login failed: {response.get_json()}"

    data = response.get_json()
    assert 'message' in data and 'successful' in data['message'].lower(), "Login response should contain success message"


def test_e2e_login_student_a(e2e_client):
    """Verify student A user can log in with correct credentials."""
    student_a_password = os.environ.get('E2E_STUDENT_A_PASSWORD', 'StudentA123!')

    response = e2e_client.post('/api/v1/auth/login', json={
        'email': 'student_a@test.com',
        'password': student_a_password
    })
    assert response.status_code == 200, f"Student A login failed: {response.get_json()}"


def test_e2e_login_student_b(e2e_client):
    """Verify student B user can log in with correct credentials."""
    student_b_password = os.environ.get('E2E_STUDENT_B_PASSWORD', 'StudentB123!')

    response = e2e_client.post('/api/v1/auth/login', json={
        'email': 'student_b@test.com',
        'password': student_b_password
    })
    assert response.status_code == 200, f"Student B login failed: {response.get_json()}"


def test_e2e_login_wrong_password(e2e_client):
    """Verify login fails with incorrect password."""
    admin_email = os.environ.get('E2E_ADMIN_EMAIL', 'admin@nexatrace.test')

    response = e2e_client.post('/api/v1/auth/login', json={
        'email': admin_email,
        'password': 'WrongPassword123!'
    })
    assert response.status_code == 401, f"Wrong password should fail: {response.get_json()}"
    data = response.get_json()
    assert 'Invalid email or password' in data.get('message', '')


def test_e2e_login_wrong_email(e2e_client):
    """Verify login fails with non-existent email."""
    response = e2e_client.post('/api/v1/auth/login', json={
        'email': 'nonexistent@test.com',
        'password': 'SomePassword123!'
    })
    assert response.status_code == 401, f"Wrong email should fail: {response.get_json()}"
