"""
backend/run.py
Development entry point. Production uses a WSGI server (gunicorn, waitress).
Honors DATABASE_URL, RATE_LIMIT_ENABLED, and E2E environment variables.
"""

import os

from app import create_app

# Set defaults for E2E mode
if os.environ.get('E2E') == '1':
    os.environ.setdefault('RATE_LIMIT_ENABLED', 'false')
    os.environ.setdefault('MFA_ENABLED', 'false')

app = create_app()

if __name__ == "__main__":
    # In E2E mode, disable debug and reloader for stable testing
    if os.environ.get('E2E') == '1':
        app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)
    else:
        app.run(host="0.0.0.0", port=5000, debug=app.debug, use_reloader=False)

