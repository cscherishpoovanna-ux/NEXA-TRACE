#!/usr/bin/env python3
"""
E2E Test Server Launcher.

Sets up the E2E database and starts the Flask server on port 5000.
This is a single-process solution for Playwright E2E tests.

Usage:
    python scripts/e2e_serve.py
"""

import os
import sys

# Get the database path using the same logic as e2e_setup.py
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
db_path = os.path.join(backend_dir, 'instance', 'e2e.db')
db_url = 'sqlite:///' + db_path.replace('\\', '/')

# Set environment variables BEFORE importing the app
os.environ['E2E'] = '1'
os.environ['DATABASE_URL'] = db_url
os.environ['FLASK_ENV'] = 'development'
os.environ['MFA_ENABLED'] = 'false'
os.environ['RATE_LIMIT_ENABLED'] = 'false'
os.environ['E2E_ADMIN_EMAIL'] = os.environ.get('E2E_ADMIN_EMAIL', 'admin@nexatrace.test')
os.environ['E2E_ADMIN_PASSWORD'] = os.environ.get('E2E_ADMIN_PASSWORD', 'DemoPass123!')
os.environ['E2E_STUDENT_A_PASSWORD'] = os.environ.get('E2E_STUDENT_A_PASSWORD', 'StudentA123!')
os.environ['E2E_STUDENT_B_PASSWORD'] = os.environ.get('E2E_STUDENT_B_PASSWORD', 'StudentB123!')

# Run the setup script to create the database
print("Running E2E database setup...")
import subprocess

result = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), 'e2e_setup.py'), '--db', db_path])
if result.returncode != 0:
    print("ERROR: E2E database setup failed", file=sys.stderr)
    sys.exit(1)

print("\nStarting E2E test server on port 5000...")

# Add the app directory to the path
sys.path.insert(0, backend_dir)

from app import create_app

app = create_app("development")

# Run the Flask development server
app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)
