"""
backend/app/utils/errors.py
Centralised JSON error handling with a consistent envelope:
  {"error": {"code": "...", "message": "..."}}
"""

import logging
from http import HTTPStatus

from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

logger = logging.getLogger(__name__)


def _error_response(code: str, message: str, http_status: int):
    """Build the standard error envelope."""
    response = jsonify({"error": {"code": code, "message": message}})
    response.status_code = http_status
    return response


def register_error_handlers(app: Flask) -> None:
    """Attach all error handlers to the Flask app."""

    @app.errorhandler(400)
    def bad_request(e):
        return _error_response("BAD_REQUEST", str(e.description), 400)

    @app.errorhandler(401)
    def unauthorized(e):
        return _error_response("UNAUTHORIZED", "Authentication required.", 401)

    @app.errorhandler(403)
    def forbidden(e):
        return _error_response("FORBIDDEN", "You do not have permission to perform this action.", 403)

    @app.errorhandler(404)
    def not_found(e):
        return _error_response("NOT_FOUND", "The requested resource was not found.", 404)

    @app.errorhandler(405)
    def method_not_allowed(e):
        return _error_response("METHOD_NOT_ALLOWED", "HTTP method not allowed on this endpoint.", 405)

    @app.errorhandler(409)
    def conflict(e):
        return _error_response("CONFLICT", str(e.description), 409)

    @app.errorhandler(422)
    def unprocessable(e):
        return _error_response("UNPROCESSABLE_ENTITY", str(e.description), 422)

    @app.errorhandler(429)
    def rate_limited(e):
        return _error_response("RATE_LIMITED", "Too many requests.", 429)

    @app.errorhandler(500)
    def internal_error(e):
        logger.exception("Unhandled server error: %s", e)
        return _error_response("INTERNAL_SERVER_ERROR", "An unexpected error occurred.", 500)

    @app.errorhandler(HTTPException)
    def handle_http_exception(e: HTTPException):
        """Catch-all for other HTTP exceptions."""
        status = e.code or 500
        code_name = HTTPStatus(status).name if status in [s.value for s in HTTPStatus] else "HTTP_ERROR"
        return _error_response(code_name, e.description or "An error occurred.", status)

    @app.errorhandler(Exception)
    def handle_unhandled_exception(e: Exception):
        """Catch truly unhandled exceptions and return a safe 500."""
        logger.exception("Unhandled exception: %s", e)
        return _error_response("INTERNAL_SERVER_ERROR", "An unexpected error occurred.", 500)

