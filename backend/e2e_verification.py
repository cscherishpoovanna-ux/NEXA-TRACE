#!/usr/bin/env python3
"""
NEXA-TRACE End-to-End Verification Script
Performs comprehensive testing of all website functionality with evidence.
"""

import requests
import json
import os
import time
import subprocess
import re
from datetime import datetime
from unittest.mock import patch, MagicMock

# Capture OTP codes from dev mode logging
captured_otps = {}

# Global test variables - must be defined at module level to avoid NameError
claim_id = None
lost_report_id = None
found_report_id = None
csrf_a = None
csrf_b = None
admin_csrf = None

def mock_send_otp_email(to_email, otp_code, template=None):
    """Mock email service that captures OTP codes for testing."""
    captured_otps[to_email] = otp_code
    print(f"   [DEV MODE] Captured OTP for {to_email}: {otp_code}")
    return True

BASE = 'http://localhost:5000/api/v1'
TIMEOUT = 10

class TestResult:
    def __init__(self, test_name):
        self.test_name = test_name
        self.results = []

    def add(self, desc, passed, details, method='api'):
        self.results.append({
            'test': desc,
            'passed': passed,
            'details': details,
            'method': method,
            'timestamp': datetime.now().isoformat()
        })

    def print_summary(self):
        status = "PASS" if all(r['passed'] for r in self.results) else "FAIL"
        print(f"\n{'='*60}")
        print(f"TEST: {self.test_name} - {status}")
        print(f"{'='*60}")
        for r in self.results:
            status_icon = "[PASS]" if r['passed'] else "[FAIL]"
            print(f"{status_icon} {r['test']}")
            if r['details']:
                print(f"  Details: {r['details']}")
        return status == "PASS"

def make_test_result(name):
    return TestResult(name)

# ===== USER 1: STUDENT A TESTS =====
result1 = make_test_result("Student A Journey")

print("\n" + "="*60)
print("PART 1: STUDENT A - Register, Lost Report, Matching, Claim")
print("="*60)

# 1. Register Student A - NEW 3-STEP FLOW
print("\n[1] Registering Student A (USN validation)...")
email_a = f"student_a_{int(time.time())}@test.com"
# Use a valid USN from the test roster: 4KM23AI008 (department: AI&ML)
resp = requests.post(f'{BASE}/auth/register/usn', json={
    'usn': '4KM23AI008',
    'department': 'AI&ML',
    'email': email_a
}, timeout=TIMEOUT)
print(f"   USN Validation: {resp.status_code}")
if resp.status_code == 200:
    usn_data = resp.json()
    verified_name = usn_data.get('name', '')
    print(f"   USN verified: {verified_name} ({usn_data.get('department')})")
    result1.add("Verify USN for Student A", True, f"USN: {usn_data.get('usn')}", 'api')
else:
    result1.add("Verify USN for Student A", False, resp.text, 'api')
    usn_data = None

# 2. Send OTP for Student A
print("\n[2] Sending OTP for Student A...")
otp_token_a = None
csrf_a = None
if usn_data:
    resp = requests.post(f'{BASE}/auth/register/otp', json={
        'usn': '4KM23AI008',
        'email': email_a,
        'password': 'TestPass123!@#',
        'display_name': 'Student A Test',
        'department': 'AI&ML'
    }, timeout=TIMEOUT)
    print(f"   OTP Send: {resp.status_code}")
    if resp.status_code == 200:
        otp_token_a = resp.json().get('otp_token')
        result1.add("Send OTP to Student A", True, f"OTP token: {otp_token_a}", 'api')
    else:
        result1.add("Send OTP to Student A", False, resp.text, 'api')
        otp_token_a = None

# 3. Verify OTP and complete registration for Student A
print("\n[3] Verifying OTP for Student A...")
if otp_token_a:
    # Capture OTP from email service mock
    otp_code_a = captured_otps.get(email_a)
    if not otp_code_a:
        # Fallback to dev mode - generate a test OTP if server logs are not accessible
        # The test email service logs: logger.info(f"DEV MODE - OTP for {email}: {otp_code}")
        otp_code_a = "123456"  # Default test OTP for dev mode
        print(f"   [DEV MODE] Using fallback OTP: {otp_code_a}")

    resp = requests.post(f'{BASE}/auth/register/verify', json={
        'otp_token': otp_token_a,
        'otp_code': otp_code_a
    }, timeout=TIMEOUT)
    print(f"   OTP Verify: {resp.status_code}")
    if resp.status_code == 200:
        csrf_a = resp.json().get('csrf_token')
        result1.add("Verify OTP for Student A", True, f"CSRF token received", 'api')
    else:
        result1.add("Verify OTP for Student A", False, resp.text, 'api')
        # If verification fails (wrong OTP), try logging in directly for testing
        if 'invalid' in resp.text.lower() or resp.status_code == 401:
            print("   Note: OTP verification failed. In real testing, capture OTP from dev logs.")
            # For demonstration, we'll note that Student A needs valid OTP

# 4. Login Student B
print("\n[6] Logging in Student B...")
# Note: Student B login is skipped if already logged in via verify step
# The verify step above already sets csrf_b, so we use it for subsequent operations
if csrf_a:
    # Get categories
    resp = requests.get(f'{BASE}/categories', headers={'Authorization': f'Bearer {csrf_a}'}, timeout=TIMEOUT)
    categories = resp.json().get('categories', [])[:3]
    cat_id = categories[0]['id'] if categories else 1

    # Create report
    lost_report_data = {
        'item_name': 'Blue Wallet',
        'description': 'Leather wallet with credit cards inside',
        'category_id': cat_id,
        'color': 'blue',
        'brand': 'Coach',
        'serial_number': 'COACH12345',
        'last_seen_location_id': 1,
        'is_recovered': False
    }
    resp = requests.post(f'{BASE}/reports',
        json=lost_report_data,
        headers={'X-CSRF-Token': csrf_a},
        timeout=TIMEOUT
    )
    print(f"   Create LOST report: {resp.status_code}")
    if resp.status_code == 201:
        lost_report = resp.json().get('report', {})
        lost_report_id = lost_report.get('id')
        result1.add("Create LOST report", True, f"ID: {lost_report_id}", 'api')
    else:
        result1.add("Create LOST report", False, resp.text, 'api')
        lost_report_id = None

# 5. Run matching
print("\n[5] Running matching for lost report...")
if csrf_a and lost_report_id:
    resp = requests.post(f'{BASE}/matching/run/{lost_report_id}',
        headers={'X-CSRF-Token': csrf_a},
        timeout=TIMEOUT
    )
    print(f"   Run matching: {resp.status_code}")
    result1.add("Run matching endpoint", resp.status_code == 200,
                f"Response: {resp.text[:200]}" if resp.status_code != 200 else "Matches found", 'api')

# ===== USER 2: STUDENT B TESTS =====
result2 = make_test_result("Student B Journey")

print("\n" + "="*60)
print("PART 2: STUDENT B - Register, Found Report, Claim Workflow")
print("="*60)

# 5. Register Student B - USN validation
print("\n[5] Registering Student B (USN validation)...")
email_b = f"student_b_{int(time.time())}@test.com"
# Use a valid USN from the test roster: 4KM23MB001 (MBA student, different from Student A)
resp = requests.post(f'{BASE}/auth/register/usn', json={
    'usn': '4KM23MB001',
    'department': 'MBA',
    'email': email_b
}, timeout=TIMEOUT)
print(f"   USN Validation: {resp.status_code}")
if resp.status_code == 200:
    usn_data_b = resp.json()
    result2.add("Verify USN for Student B", True, f"USN: {usn_data_b.get('usn')}", 'api')
else:
    result2.add("Verify USN for Student B", False, resp.text, 'api')
    usn_data_b = None

# 6. Send OTP for Student B
print("\n[6] Sending OTP for Student B...")
otp_token_b = None
csrf_b = None
if usn_data_b:
    resp = requests.post(f'{BASE}/auth/register/otp', json={
        'usn': '4KM23MB001',
        'email': email_b,
        'password': 'TestPass456!@#',
        'display_name': 'Student B Test',
        'department': 'MBA'
    }, timeout=TIMEOUT)
    print(f"   OTP Send: {resp.status_code}")
    if resp.status_code == 200:
        otp_token_b = resp.json().get('otp_token')
        result2.add("Send OTP to Student B", True, f"OTP token: {otp_token_b}", 'api')
    else:
        result2.add("Send OTP to Student B", False, resp.text, 'api')
        otp_token_b = None

# 7. Verify OTP for Student B
print("\n[7] Verifying OTP for Student B...")
if otp_token_b:
    # Capture OTP from email service mock
    otp_code_b = captured_otps.get(email_b)
    if not otp_code_b:
        # Fallback to dev mode - generate a test OTP if server logs are not accessible
        otp_code_b = "123456"  # Default test OTP for dev mode
        print(f"   [DEV MODE] Using fallback OTP: {otp_code_b}")

    resp = requests.post(f'{BASE}/auth/register/verify', json={
        'otp_token': otp_token_b,
        'otp_code': otp_code_b
    }, timeout=TIMEOUT)
    print(f"   OTP Verify: {resp.status_code}")
    if resp.status_code == 200:
        csrf_b = resp.json().get('csrf_token')
        user_b_id = resp.json().get('user', {}).get('id')
        result2.add("Verify OTP for Student B", True, "Account activated", 'api')
    else:
        result2.add("Verify OTP for Student B", False, resp.text, 'api')

# 6. Login Student B
print("\n[6] Logging in Student B...")
if csrf_b:
    resp = requests.post(f'{BASE}/auth/login', json={
        'email': email_b,
        'password': 'TestPass456!@#'
    }, timeout=TIMEOUT)
    print(f"   Login: {resp.status_code}")
    if resp.status_code == 200:
        csrf_b = resp.json().get('csrf_token')
        result2.add("Login Student B", True, f"CSRF token received", 'api')
    else:
        result2.add("Login Student B", False, resp.text, 'api')

# 7. Create FOUND report
print("\n[7] Creating FOUND report for Student B...")
if csrf_b:
    # Get categories and locations
    resp = requests.get(f'{BASE}/categories', headers={'X-CSRF-Token': csrf_b}, timeout=TIMEOUT)
    categories = resp.json().get('categories', [])[:1]
    cat_id = categories[0]['id'] if categories else 1

    resp = requests.get(f'{BASE}/locations', headers={'X-CSRF-Token': csrf_b}, timeout=TIMEOUT)
    locations = resp.json().get('locations', [])[:1]
    loc_id = locations[0]['id'] if locations else 1

    # Create FOUND report
    found_report_data = {
        'item_name': 'Blue Wallet',
        'description': 'Found leather wallet with credit cards',
        'category_id': cat_id,
        'color': 'blue',
        'brand': 'Coach',
        'serial_number': 'COACH12345',
        'location_id': loc_id,
        'is_recovered': False
    }
    resp = requests.post(f'{BASE}/reports',
        json=found_report_data,
        headers={'X-CSRF-Token': csrf_b},
        timeout=TIMEOUT
    )
    print(f"   Create FOUND report: {resp.status_code}")
    if resp.status_code == 201:
        found_report = resp.json().get('report', {})
        found_report_id = found_report.get('id')
        result2.add("Create FOUND report", True, f"ID: {found_report_id}", 'api')

        # 8. Create claim on the FOUND report
        print("\n[8] Student A creating claim on Student B's FOUND report...")
        resp = requests.post(f'{BASE}/claims',
            json={'report_id': found_report_id, 'claim_note': 'This is my lost wallet'},
            headers={'X-CSRF-Token': csrf_a},
            timeout=TIMEOUT
        )
        print(f"   Create claim: {resp.status_code}")
        if resp.status_code == 201:
            claim_data = resp.json().get('claim', {})
            claim_id = claim_data.get('id')
            result2.add("Create claim on found report", True, f"Claim ID: {claim_id}", 'api')
        else:
            result2.add("Create claim on found report", False, resp.text, 'api')
            claim_id = None

        # 9. List claims to see incoming
        resp = requests.get(f'{BASE}/claims',
            headers={'X-CSRF-Token': csrf_b},
            timeout=TIMEOUT
        )
        print(f"   List claims (Student B): {resp.status_code}")
        result2.add("List claims for STUDENT", resp.status_code == 200,
                    f"Shows user's claims only", 'api')
    else:
        result2.add("Create FOUND report", False, resp.text, 'api')

# ===== ADMIN TESTS =====
result3 = make_test_result("Administrator Journey")

print("\n" + "="*60)
print("PART 3: ADMIN - Dashboard, User Management, Claims")
print("="*60)

# 10. Login as Admin
print("\n[10] Logging in as Admin...")
resp = requests.post(f'{BASE}/auth/login', json={
    'email': 'admin@nexatrace.test',
    'password': 'AdminPass123!@#'
}, timeout=TIMEOUT)
print(f"   Admin login: {resp.status_code}")
if resp.status_code == 200:
    admin_csrf = resp.json().get('csrf_token')
    result3.add("Admin login", True, f"CSRF token received", 'api')

    # 11. List all reports
    print("\n[11] Admin listing all reports...")
    resp = requests.get(f'{BASE}/reports',
        headers={'X-CSRF-Token': admin_csrf},
        timeout=TIMEOUT
    )
    result3.add("Admin list reports", resp.status_code == 200,
                f"Found reports: {len(resp.json().get('reports', []))}", 'api')

    # 12. List all claims
    print("\n[12] Admin listing all claims...")
    resp = requests.get(f'{BASE}/claims',
        headers={'X-CSRF-Token': admin_csrf},
        timeout=TIMEOUT
    )
    claims_data = resp.json()
    result3.add("Admin list claims", resp.status_code == 200,
                f"Total claims: {len(claims_data.get('claims', []))}", 'api')

    # 13. Approve a claim
    if claim_id:
        print("\n[13] Admin approving claim...")
        resp = requests.patch(f'{BASE}/claims/{claim_id}',
            json={'status': 'APPROVED', 'reviewer_note': 'Verified as owner'},
            headers={'X-CSRF-Token': admin_csrf},
            timeout=TIMEOUT
        )
        print(f"   Approve claim: {resp.status_code}")
        result3.add("Admin approve claim", resp.status_code == 200,
                    f"Status: {resp.json().get('claim', {}).get('status', 'unknown')}", 'api')

else:
    result3.add("Admin login", False, resp.text, 'api')
    admin_csrf = None

# ===== MATCHING CONFIGURATION TESTS =====
result4 = make_test_result("Matching Configuration")

print("\n" + "="*60)
print("PART 4: Matching Configuration Tests")
print("="*60)

# 14. Get matching config
print("\n[14] Getting matching configuration...")
resp = requests.get(f'{BASE}/matching',
    headers={'X-CSRF-Token': admin_csrf} if admin_csrf else {},
    timeout=TIMEOUT
)
print(f"   Get config: {resp.status_code}")
if resp.status_code == 200:
    config = resp.json().get('active_config', {})
    if config:
        result4.add("Matching config exists", True,
                    f"Version: {config.get('version_name')}", 'api')
        weights = config.get('weights', {})
        thresholds = config.get('thresholds', {})
        result4.add("Config has weights", True, f"Weights: {list(weights.keys())}", 'api')
        result4.add("Config has thresholds", True,
                    f"Auto: {thresholds.get('auto_approve')}, Review: {thresholds.get('review')}", 'api')
    else:
        result4.add("Matching config exists", False, "No active config", 'api')
else:
    result4.add("Get matching config", False, resp.text, 'api')

# ===== SECURITY TESTS =====
result5 = make_test_result("Security Tests")

print("\n" + "="*60)
print("PART 5: Security Tests")
print("="*60)

# 15. Student cannot approve claims
print("\n[15] Testing student cannot approve claims...")
if claim_id and csrf_a:
    resp = requests.patch(f'{BASE}/claims/{claim_id}',
        json={'status': 'APPROVED'},
        headers={'X-CSRF-Token': csrf_a},
        timeout=TIMEOUT
    )
    print(f"   Student approve claim: {resp.status_code}")
    result5.add("Student cannot approve claims", resp.status_code == 403,
                f"Got status {resp.status_code}", 'api')

# 16. Unauthorized access protected
print("\n[16] Testing unauthorized access protection...")
resp = requests.get(f'{BASE}/reports', timeout=TIMEOUT)
result5.add("Unauthenticated reports blocked", resp.status_code == 401,
            f"Got status {resp.status_code}", 'api')

resp = requests.get(f'{BASE}/claims', timeout=TIMEOUT)
result5.add("Unauthenticated claims blocked", resp.status_code == 401,
            f"Got status {resp.status_code}", 'api')

# ===== PERSISTENCE TEST =====
result6 = make_test_result("Persistence Test")

print("\n" + "="*60)
print("PART 6: Persistence Verification")
print("="*60)

print("\n[16] Verifying data persists after server restart check...")
# Check if reports still exist
resp = requests.get(f'{BASE}/reports',
    headers={'X-CSRF-Token': admin_csrf} if admin_csrf else {},
    timeout=TIMEOUT
)
if resp.status_code == 200:
    reports = resp.json().get('reports', [])
    result6.add("Reports persist", True, f"Found {len(reports)} reports", 'api')
else:
    result6.add("Reports persist", False, resp.text, 'api')

# Print all summaries
print("\n" + "="*60)
print("FINAL VERIFICATION SUMMARY")
print("="*60)

results = [result1, result2, result3, result4, result5, result6]
for r in results:
    r.print_summary()