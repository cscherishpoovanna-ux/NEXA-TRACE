"""
backend/app/api/v1/health.py
GET /api/v1/health — returns app status and DB connectivity.
"""

import logging

from flask import jsonify
from sqlalchemy import text

from app import db
from app.api.v1 import api_v1_bp

logger = logging.getLogger(__name__)


@api_v1_bp.get("/health")
def health():
    """
    Health check endpoint.
    Returns:
      200: system is healthy
      503: database cannot be reached
    """
    db_status = "connected"
    db_error = None
    http_code = 200

    try:
        db.session.execute(text("SELECT 1"))
    except Exception as exc:
        logger.warning("Health check DB query failed: %s", exc)
        db_status = "unreachable"
        db_error = str(exc)
        http_code = 503

    payload = {
        "status": "healthy" if http_code == 200 else "degraded",
        "database": {
            "status": db_status,
        },
    }
    if db_error:
        payload["database"]["error"] = db_error

    return jsonify(payload), http_code
