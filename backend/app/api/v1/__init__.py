"""
backend/app/api/v1/__init__.py
API v1 blueprint — registers all sub-blueprints.
"""

from flask import Blueprint

api_v1_bp = Blueprint("api_v1", __name__)

# Import route modules so their @api_v1_bp.route decorators register
# noqa: E402, F401 -- imports at module level are intentional for route registration
from app.api.v1 import (
    auth,  # noqa: E402, F401
    claims,  # noqa: E402, F401
    health,  # noqa: E402, F401
    notifications,  # noqa: E402, F401
    reports,  # noqa: E402, F401
)

# Register sub-blueprints with api_v1_bp
# This happens at module level to ensure it only runs once
api_v1_bp.register_blueprint(auth.auth_bp)
api_v1_bp.register_blueprint(reports.reports_bp)
api_v1_bp.register_blueprint(notifications.notifications_bp)
api_v1_bp.register_blueprint(claims.claims_bp)
