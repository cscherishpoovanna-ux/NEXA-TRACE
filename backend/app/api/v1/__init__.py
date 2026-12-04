"""
backend/app/api/v1/__init__.py
API v1 blueprint — registers all sub-blueprints.
"""

from flask import Blueprint

api_v1_bp = Blueprint("api_v1", __name__)

# Import route modules so their @api_v1_bp.route decorators register
from app.api.v1 import health  # noqa: E402, F401

