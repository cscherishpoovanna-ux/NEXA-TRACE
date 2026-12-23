#!/usr/bin/env python3
"""E2E test script for NEXA-TRACE."""
import json
import os

import requests

BASE_URL = "http://localhost:5000/api/v1"

def test_login():
    """Test login with admin credentials."""
    session = requests.Session()

    # Login - credentials from environment variables
    admin_email = os.environ.get('TEST_ADMIN_EMAIL')
    admin_password = os.environ.get('TEST_ADMIN_PASSWORD')
    if not admin_email or not admin_password:
        print("ERROR: TEST_ADMIN_EMAIL and TEST_ADMIN_PASSWORD environment variables must be set")
        print("Set them with: export TEST_ADMIN_EMAIL='admin@kit.edu.in' TEST_ADMIN_PASSWORD='your_password'")
        return None
    resp = session.post(f"{BASE_URL}/auth/login", json={
        "email": admin_email,
        "password": admin_password
    })
    print(f"Login: {resp.status_code}")
    print(json.dumps(resp.json(), indent=2)[:500])

    if resp.status_code != 200:
        print("Login failed!")
        return None

    csrf_token = resp.json().get("csrf_token")
    user = resp.json().get("user", {})
    print(f"\nLogged in as: {user.get('email')} (role: {user.get('role')})")
    print(f"CSRF Token: {csrf_token[:20]}...")

    return session, csrf_token

def test_create_report(session, csrf_token):
    """Test creating a lost item report."""
    resp = session.post(f"{BASE_URL}/reports",
        json={
            "title": "Lost Laptop",
            "item_name": "MacBook Pro",
            "description": "Silver MacBook Pro 16 inch",
            "category_slug": "electronics",
            "report_type": "LOST",
            "color": "Silver",
            "brand": "Apple",
            "serial_number": "C02XXXXXXYZ"
        },
        headers={"X-CSRF-Token": csrf_token}
    )
    print(f"\nCreate Lost Report: {resp.status_code}")
    data = resp.json()
    print(json.dumps(data, indent=2)[:800])
    return data.get("report", {}).get("id")

def test_create_found_report(session, csrf_token):
    """Test creating a found item report."""
    resp = session.post(f"{BASE_URL}/reports",
        json={
            "title": "Found Wallet",
            "item_name": "Black Wallet",
            "description": "Leather wallet with cards",
            "category_slug": "accessories",
            "report_type": "FOUND",
            "color": "Black"
        },
        headers={"X-CSRF-Token": csrf_token}
    )
    print(f"\nCreate Found Report: {resp.status_code}")
    data = resp.json()
    print(json.dumps(data, indent=2)[:800])
    return data.get("report", {}).get("id")

def test_run_matching(session, csrf_token, report_id):
    """Test running matching for a found report."""
    resp = session.post(f"{BASE_URL}/matching/run/{report_id}",
        headers={"X-CSRF-Token": csrf_token}
    )
    print(f"\nRun Matching: {resp.status_code}")
    print(json.dumps(resp.json(), indent=2)[:800])

def test_categories(session):
    """Test getting categories."""
    resp = session.get(f"{BASE_URL}/categories")
    print(f"\nGet Categories: {resp.status_code}")
    print(json.dumps(resp.json(), indent=2)[:500])

def test_buildings(session):
    """Test getting buildings."""
    resp = session.get(f"{BASE_URL}/buildings")
    print(f"\nGet Buildings: {resp.status_code}")
    print(json.dumps(resp.json(), indent=2)[:800])

def test_locations(session):
    """Test getting locations."""
    resp = session.get(f"{BASE_URL}/locations")
    print(f"\nGet Locations: {resp.status_code}")
    print(json.dumps(resp.json(), indent=2)[:1000])

def main():
    print("=" * 60)
    print("NEXA-TRACE E2E Test")
    print("=" * 60)

    result = test_login()
    if not result:
        return
    session, csrf_token = result

    # Test data endpoints
    test_categories(session)
    test_buildings(session)
    test_locations(session)

    # Test report creation
    lost_id = test_create_report(session, csrf_token)
    found_id = test_create_found_report(session, csrf_token)

    # Test matching
    if found_id:
        test_run_matching(session, csrf_token, found_id)

    print("\n" + "=" * 60)
    print("E2E Test Complete!")
    print("=" * 60)

if __name__ == "__main__":
    main()
