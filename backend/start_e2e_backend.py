#!/usr/bin/env python3
"""
E2E Backend Startup Script.
Starts the Flask backend server configured for E2E testing.

Usage:
    python start_e2e_backend.py

Environment Variables:
    E2E_ADMIN_EMAIL - Email for the E2E admin user (default: admin@nexatrace.test)
    E2E_ADMIN_PASSWORD - Password for the E2E admin user
    DATABASE_URL - Database connection URL (default: sqlite:///instance/e2e.db)
"""

import os
import subprocess
import sys

# Set defaults before importing app
os.environ.setdefault('DATABASE_URL', 'sqlite:///instance/e2e.db')
os.environ.setdefault('FLASK_ENV', 'development')
os.environ.setdefault('MFA_ENABLED', 'false')
os.environ.setdefault('BOOTSTRAP_SUPERADMIN_PASSWORD', 'DemoPass123!')
os.environ.setdefault('E2E_ADMIN_PASSWORD', 'DemoPass123!')
os.environ.setdefault('E2E_ADMIN_EMAIL', 'admin@nexatrace.test')
os.environ.setdefault('E2E_STUDENT_A_PASSWORD', 'StudentA123!')
os.environ.setdefault('E2E_STUDENT_B_PASSWORD', 'StudentB123!')
os.environ.setdefault('RATE_LIMIT_ENABLED', 'false')

def main():
    # Change to backend directory
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(backend_dir)

    # Add backend to path
    sys.path.insert(0, backend_dir)

    # Get absolute path for database (use 3 slashes for relative absolute paths)
    db_path = os.path.join(backend_dir, 'instance', 'e2e.db')
    db_url = 'sqlite:///' + db_path.replace('\\', '/')

    # First run the e2e setup
    print("Running E2E database setup...")
    env = os.environ.copy()
    env['DATABASE_URL'] = db_url
    env['E2E_ADMIN_PASSWORD'] = os.environ.get('E2E_ADMIN_PASSWORD', 'DemoPass123!')
    env['E2E_ADMIN_EMAIL'] = os.environ.get('E2E_ADMIN_EMAIL', 'admin@nexatrace.test')
    env['E2E_STUDENT_A_PASSWORD'] = os.environ.get('E2E_STUDENT_A_PASSWORD', 'StudentA123!')
    env['E2E_STUDENT_B_PASSWORD'] = os.environ.get('E2E_STUDENT_B_PASSWORD', 'StudentB123!')

    setup_result = subprocess.run(
        [sys.executable, 'scripts/e2e_setup.py'],
        check=True,
        env=env
    )
    print("Database setup complete.")

    # Then start the Flask server
    print("Starting Flask backend server on port 5000...")
    os.environ['DATABASE_URL'] = db_url
    from app import create_app
    app = create_app('development')
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)

if __name__ == "__main__":
    main()
