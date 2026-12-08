"""
tests/test_auth.py
Tests for authentication routes.
"""

import pytest
from app.models.user import UserRole


def test_register_student_user(client):
    """Test student user registration."""
    # USN format: 2 letters + 2 digits + 1 letter + 2 digits + 1 letter + 3-4 digits
    # Example: AL12A12B123
    response = client.post("/api/v1/auth/register", json={
        "email": "student@kit.edu.in",
        "password": "Password123!",
        "display_name": "Test Student",
        "usn": "AL12A12B123"
    })
    assert response.status_code == 201, f"Got {response.status_code}: {response.get_json()}"
    data = response.get_json()
    assert data["message"] == "Registration successful"
    assert "user" in data
    assert data["user"]["email"] == "student@kit.edu.in"
    assert data["user"]["role"] == "STUDENT"
    assert "csrf_token" in data


def test_register_staff_user(client):
    """Test staff user registration with optional department field."""
    response = client.post("/api/v1/auth/register", json={
        "email": "staff@kit.edu.in",
        "password": "Password123!",
        "display_name": "Test Staff",
        "role": "STAFF",
        "department": "Computer Science"
    })
    assert response.status_code == 201, f"Got {response.status_code}: {response.get_json()}"
    data = response.get_json()
    assert data["message"] == "Registration successful"
    assert data["user"]["role"] == "STAFF"
    assert data["user"]["department"] == "Computer Science"


def test_login_user(client):
    """Test user login."""
    # First register a user
    reg_response = client.post("/api/v1/auth/register", json={
        "email": "login@kit.edu.in",
        "password": "Password123!",
        "display_name": "Test Login",
        "usn": "AL12A12B124"
    })
    assert reg_response.status_code == 201

    # Then login
    response = client.post("/api/v1/auth/login", json={
        "email": "login@kit.edu.in",
        "password": "Password123!"
    })
    assert response.status_code == 200
    data = response.get_json()
    assert data["message"] == "Login successful"
    assert "user" in data
    assert data["user"]["email"] == "login@kit.edu.in"
    assert "csrf_token" in data


def test_register_duplicate_email(client):
    """Test that duplicate email registration fails."""
    response = client.post("/api/v1/auth/register", json={
        "email": "dup@kit.edu.in",
        "password": "Password123!",
        "display_name": "Test Student",
        "usn": "AL12A12B125"
    })
    assert response.status_code == 201

    # Try to register same email again
    response2 = client.post("/api/v1/auth/register", json={
        "email": "dup@kit.edu.in",
        "password": "Password456!",
        "display_name": "Another Student",
        "usn": "AL12A12B126"
    })
    assert response2.status_code == 409
    assert "already registered" in response2.get_json()["message"]


def test_register_weak_password(client):
    """Test that weak passwords are rejected."""
    response = client.post("/api/v1/auth/register", json={
        "email": "weak@kit.edu.in",
        "password": "weak",  # Too short, no uppercase, no digit, no special char
        "display_name": "Weak Password User",
        "usn": "AL12A12B127"
    })
    assert response.status_code == 400

def test_register_ktu_usn_format(client):
    """Test that KTU format USN is accepted."""
    response = client.post("/api/v1/auth/register", json={
        "email": "ktu@kit.edu.in",
        "password": "Password123!",
        "display_name": "KTU Student",
        "usn": "21AL123ABC"  # KTU format
    })
    assert response.status_code == 201, f"Got {response.status_code}: {response.get_json()}"
    data = response.get_json()
    assert data["user"]["usn"] == "21AL123ABC"


def test_register_invalid_usn(client):
    """Test that invalid USN format is rejected."""
    response = client.post("/api/v1/auth/register", json={
        "email": "invalid@kit.edu.in",
        "password": "Password123!",
        "display_name": "Invalid USN User",
        "usn": "INVALID123"  # Invalid format
    })
    assert response.status_code == 400
