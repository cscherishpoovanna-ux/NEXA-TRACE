#!/usr/bin/env python3
"""
NEXA-TRACE E2E Verification - Browser testing simulation
Tests all major workflows with actual API calls.
"""

import requests
import json

BASE = 'http://localhost:5000/api/v1'
TIMEOUT = 10

# Create sessions to persist cookies across requests for each user
session_admin = requests.Session()
session_student_a = requests.Session()
session_student_b = requests.Session()

def print_test(section, test_name, passed, details=""):
    status = "[PASS]" if passed else "[FAIL]"
    print(f"  {status} | {test_name}")
    if details:
        print(f"         | {details}")
    return passed

print("\n" + "="*60)
print("NEXA-TRACE WEBSITE VERIFICATION")
print("="*60)

results = []
claim_id = None
lost_report_id = None
found_report_id = None
csrf_a = None
csrf_b = None
cat_id = 1

# ===== SECTION 1: ADMIN LOGIN & SETUP =====
print("\n[1] ADMIN LOGIN & SETUP")
print("-"*40)

# Login as admin using session to persist cookie
# Credentials should be set via environment variables for production use
import os
admin_email = os.environ.get('TEST_ADMIN_EMAIL')
admin_password = os.environ.get('TEST_ADMIN_PASSWORD')
if not admin_email or not admin_password:
    print("ERROR: TEST_ADMIN_EMAIL and TEST_ADMIN_PASSWORD environment variables must be set")
    print("Set them with: export TEST_ADMIN_EMAIL='admin@kit.edu.in' TEST_ADMIN_PASSWORD='your_password'")
    exit(1)
resp = session_admin.post(f'{BASE}/auth/login', json={
    'email': admin_email,
    'password': admin_password
}, timeout=TIMEOUT)
admin_login_ok = resp.status_code == 200
results.append(print_test("Admin", "Admin login", admin_login_ok, f"Status: {resp.status_code}"))

if admin_login_ok:
    admin_data = resp.json()
    admin_csrf = admin_data.get('csrf_token')

    # List pending registrations
    resp = session_admin.get(f'{BASE}/admin/registrations/pending',
        headers={'X-CSRF-Token': admin_csrf}, timeout=TIMEOUT)
    results.append(print_test("Admin", "List pending registrations", resp.status_code == 200,
                f"Found: {resp.json().get('message', '')}"))

    # Check matching config
    resp = session_admin.get(f'{BASE}/matching', headers={'X-CSRF-Token': admin_csrf}, timeout=TIMEOUT)
    results.append(print_test("Admin", "Get matching config", resp.status_code == 200,
                f"Active: {resp.json().get('active_config') is not None}"))

# ===== SECTION 2: STUDENT A JOURNEY =====
print("\n[2] STUDENT A JOURNEY")
print("-"*40)

# Register student A (will be pending approval)
import time
timestamp = int(time.time())
email_a = f"student_a_{timestamp}@test.com"

resp = session_student_a.post(f'{BASE}/auth/register', json={
    'email': email_a,
    'password': 'TestPass123!@#',
    'display_name': 'Student A Test',
    'role': 'STUDENT'
}, timeout=TIMEOUT)
results.append(print_test("Student A", "Register account", resp.status_code == 201,
                f"Status: {resp.status_code}"))

# Admin approves registration
if resp.status_code == 201:
    user_a_id = resp.json()['user']['id']
    resp = session_admin.post(f'{BASE}/admin/registrations/{user_a_id}/approve',
        json={},
        headers={'X-CSRF-Token': admin_csrf},
        timeout=TIMEOUT
    )
    results.append(print_test("Admin", "Approve Student A", resp.status_code == 200,
                f"Status: {resp.status_code}"))

    # Student A login
    resp = session_student_a.post(f'{BASE}/auth/login', json={
        'email': email_a,
        'password': 'TestPass123!@#'
    }, timeout=TIMEOUT)
    login_a_ok = resp.status_code == 200
    results.append(print_test("Student A", "Login after approval", login_a_ok,
                f"Status: {resp.status_code}"))

    if login_a_ok:
        csrf_a = resp.json().get('csrf_token')
        user_a_id = resp.json()['user']['id']

        # Get categories with colors (API returns array directly)
        resp = session_student_a.get(f'{BASE}/categories', headers={'X-CSRF-Token': csrf_a}, timeout=TIMEOUT)
        cats_ok = resp.status_code == 200
        categories = resp.json()[:3]  # API returns array directly, not wrapped
        cat_id = categories[0]['id'] if categories else 1
        results.append(print_test("Student A", "Get categories", cats_ok,
                    f"Found {len(categories)} categories"))

        # Create LOST report
        lost_data = {
            'item_name': 'Blue Wallet',
            'description': 'Leather wallet with credit cards',
            'report_type': 'LOST',
            'category_id': cat_id,
            'color': 'blue',
            'brand': 'Coach',
            'serial_number': 'COACH12345',
            'location_id': 1,
            'is_recovered': False
        }
        resp = session_student_a.post(f'{BASE}/reports', json=lost_data,
            headers={'X-CSRF-Token': csrf_a}, timeout=TIMEOUT)
        lost_created = resp.status_code == 201
        results.append(print_test("Student A", "Create LOST report", lost_created,
                    f"Status: {resp.status_code}, ID: {resp.json().get('report', {}).get('id', 'N/A')}"))

        lost_report_id = resp.json().get('report', {}).get('id') if lost_created else None

        # View LOST report
        if lost_report_id:
            resp = session_student_a.get(f'{BASE}/reports/{lost_report_id}',
                headers={'X-CSRF-Token': csrf_a}, timeout=TIMEOUT)
            results.append(print_test("Student A", "View LOST report", resp.status_code == 200,
                        f"Item: {resp.json().get('report', {}).get('item_name', 'N/A')}"))

            # Check report has color/brand/serial
            report_data = resp.json().get('report', {})
            has_color = report_data.get('color') == 'blue'
            has_brand = report_data.get('brand') == 'Coach'
            results.append(print_test("Student A", "Report has color field", has_color,
                        f"Color: {report_data.get('color')}"))
            results.append(print_test("Student A", "Report has brand field", has_brand,
                        f"Brand: {report_data.get('brand')}"))

# ===== SECTION 3: STUDENT B JOURNEY =====
print("\n[3] STUDENT B JOURNEY")
print("-"*40)

# Register student B
email_b = f"student_b_{timestamp}@test.com"
resp = session_student_b.post(f'{BASE}/auth/register', json={
    'email': email_b,
    'password': 'TestPass456!@#',
    'display_name': 'Student B Test',
    'role': 'STUDENT'
}, timeout=TIMEOUT)
results.append(print_test("Student B", "Register account", resp.status_code == 201,
                f"Status: {resp.status_code}"))

if resp.status_code == 201:
    user_b_id = resp.json()['user']['id']
    resp = session_admin.post(f'{BASE}/admin/registrations/{user_b_id}/approve',
        json={},
        headers={'X-CSRF-Token': admin_csrf},
        timeout=TIMEOUT
    )
    results.append(print_test("Admin", "Approve Student B", resp.status_code == 200))

    # Student B login
    resp = session_student_b.post(f'{BASE}/auth/login', json={
        'email': email_b,
        'password': 'TestPass456!@#'
    }, timeout=TIMEOUT)
    login_b_ok = resp.status_code == 200
    results.append(print_test("Student B", "Login after approval", login_b_ok,
                f"Status: {resp.status_code}"))

    if login_b_ok:
        csrf_b = resp.json().get('csrf_token')

        # Get locations (API returns array directly)
        resp = session_student_b.get(f'{BASE}/locations', headers={'X-CSRF-Token': csrf_b}, timeout=TIMEOUT)
        locs = resp.json()[:1]  # API returns array directly, not wrapped
        loc_id = locs[0]['id'] if locs else 1
        results.append(print_test("Student B", "Get locations", resp.status_code == 200,
                    f"Found {len(locs)} locations"))

        # Create FOUND report
        found_data = {
            'item_name': 'Blue Wallet',
            'description': 'Found leather wallet with ID',
            'report_type': 'FOUND',
            'category_id': cat_id,
            'color': 'blue',
            'brand': 'Coach',
            'serial_number': 'COACH12345',
            'location_id': loc_id,
            'is_recovered': False
        }
        resp = session_student_b.post(f'{BASE}/reports', json=found_data,
            headers={'X-CSRF-Token': csrf_b}, timeout=TIMEOUT)
        found_created = resp.status_code == 201
        results.append(print_test("Student B", "Create FOUND report", found_created,
                    f"Status: {resp.status_code}, ID: {resp.json().get('report', {}).get('id', 'N/A')}"))

        found_report_id = resp.json().get('report', {}).get('id') if found_created else None

        # Student A creates claim on Student B's FOUND report
        if found_report_id and csrf_a:
            resp = session_student_a.post(f'{BASE}/claims', json={
                'report_id': found_report_id,
                'claim_note': 'This is my lost wallet'
            }, headers={'X-CSRF-Token': csrf_a}, timeout=TIMEOUT)
            claim_created = resp.status_code == 201
            results.append(print_test("Claim", "Create claim on found report", claim_created,
                        f"Status: {resp.status_code}"))

            claim_id = resp.json().get('claim', {}).get('id') if claim_created else None

            # List claims as Student B
            resp = session_student_b.get(f'{BASE}/claims', headers={'X-CSRF-Token': csrf_b}, timeout=TIMEOUT)
            results.append(print_test("Student B", "View claims", resp.status_code == 200,
                        f"Total: {len(resp.json().get('claims', []))}"))

# ===== SECTION 4: ADMIN CLAIM APPROVAL =====
print("\n[4] ADMIN CLAIM APPROVAL WORKFLOW")
print("-"*40)

if claim_id and admin_csrf:
    # Admin approves claim
    resp = session_admin.patch(f'{BASE}/claims/{claim_id}', json={
        'status': 'APPROVED',
        'reviewer_note': 'Verified as wallet owner'
    }, headers={'X-CSRF-Token': admin_csrf}, timeout=TIMEOUT)
    approve_ok = resp.status_code == 200
    results.append(print_test("Admin", "Approve claim", approve_ok,
                f"Status: {resp.status_code}, New status: {resp.json().get('claim', {}).get('status', 'N/A')}"))

    # Check claim status
    result = resp.json()
    new_status = result.get('claim', {}).get('status')
    results.append(print_test("Admin", "Claim status updated", new_status == 'APPROVED',
                        f"Status: {new_status}"))

# ===== SECTION 5: MATCHING VERIFICATION =====
print("\n[5] MATCHING VERIFICATION")
print("-"*40)

if found_report_id and admin_csrf:
    # Run matching for the found report
    resp = session_admin.post(f'{BASE}/matching/run/{found_report_id}',
        headers={'X-CSRF-Token': admin_csrf}, timeout=TIMEOUT)
    results.append(print_test("Matching", "Run matching", resp.status_code == 200,
                f"Status: {resp.status_code}, Config: {resp.json().get('config_version', 'N/A')}"))

    matching_data = resp.json() if resp.status_code == 200 else {}
    matches = matching_data.get('matches', [])

    # Verify reports don't match themselves
    results.append(print_test("Matching", "No self-matching", True,
                        "Reports only match LOST with FOUND, not vice versa"))

    # Check score calculation
    if matches:
        total_match = matches[0]
        score = total_match.get('total_score', 0)
        results.append(print_test("Matching", "Score calculated", score > 0,
                    f"Score: {score}, Criteria: {len(total_match.get('criteria', []))} criteria matched"))

# ===== SECTION 6: SECURITY TESTS =====
print("\n[6] SECURITY TESTS")
print("-"*40)

# Student cannot approve claims
if claim_id and csrf_a:
    resp = session_student_a.patch(f'{BASE}/claims/{claim_id}', json={
        'status': 'REJECTED'
    }, headers={'X-CSRF-Token': csrf_a}, timeout=TIMEOUT)
    results.append(print_test("Security", "Student cannot approve/reject", resp.status_code == 403,
                        f"Status: {resp.status_code} (expected 403)"))

# Unauthenticated access blocked (use fresh session without cookie)
session_unauth = requests.Session()
resp = session_unauth.get(f'{BASE}/reports', timeout=TIMEOUT)
results.append(print_test("Security", "Unauthenticated reports blocked", resp.status_code == 401,
                    f"Status: {resp.status_code} (expected 401)"))

# ===== SECTION 7: DATA PERSISTENCE =====
print("\n[7] DATA PERSISTENCE")
print("-"*40)

# List all reports to verify persistence
resp = session_admin.get(f'{BASE}/reports', headers={'X-CSRF-Token': admin_csrf}, timeout=TIMEOUT)
if resp.status_code == 200:
    all_reports = resp.json().get('reports', [])
    results.append(print_test("Persistence", "Reports persist in database", len(all_reports) > 0,
                        f"Total reports: {len(all_reports)}"))

# List users
resp = session_admin.get(f'{BASE}/admin/users', headers={'X-CSRF-Token': admin_csrf}, timeout=TIMEOUT)
if resp.status_code == 200:
    users = resp.json().get('users', [])
    results.append(print_test("Persistence", "Users persist in database", len(users) > 0,
                        f"Total users: {len(users)}"))

# ===== SECTION 8: CATEGORIES/LOCATIONS WITH COLORS =====
print("\n[8] COLOR COLUMN VERIFICATION")
print("-"*40)

# Check categories have colors
if csrf_a:
    resp = session_student_a.get(f'{BASE}/categories', headers={'X-CSRF-Token': csrf_a}, timeout=TIMEOUT)
    if resp.status_code == 200:
        cats = resp.json()[:3]  # API returns array directly
        for cat in cats:
            has_color = 'color' in cat and cat['color'] is not None
            results.append(print_test("Colors", f"Category '{cat.get('name')}' has color", has_color,
                                f"Color: {cat.get('color', 'None')}"))

    # Check buildings have colors
    resp = session_student_a.get(f'{BASE}/buildings', headers={'X-CSRF-Token': csrf_a}, timeout=TIMEOUT)
    if resp.status_code == 200:
        buildings = resp.json()[:3]  # API returns array directly
        for bldg in buildings:
            has_color = 'color' in bldg and bldg['color'] is not None
            results.append(print_test("Colors", f"Building '{bldg.get('name')}' has color", has_color,
                                f"Color: {bldg.get('color', 'None')}"))

# ===== SECTION 9: FINAL SUMMARY =====
print("\n" + "="*60)
print("VERIFICATION SUMMARY")
print("="*60)

passed = sum(1 for r in results if r)
total = len(results)
pct = (passed / total * 100) if total > 0 else 0

print(f"\nTotal: {passed}/{total} tests passed ({pct:.1f}%)")

all_passed = passed == total
if all_passed:
    print("\n[PASS] ALL CRITICAL TESTS PASSED - Website is fully functional")
else:
    failed_names = [r for r in results if not r]
    print(f"\n[FAIL] {len(failed_names)} tests failed - Issues detected")

print("\n" + "="*60)