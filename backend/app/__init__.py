"""
backend/app/__init__.py
Flask application factory.
"""

import logging
import os

from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy

# Load .env early so config classes can read it
load_dotenv()

from app.config import get_config  # noqa: E402

db = SQLAlchemy()
migrate = Migrate()

logger = logging.getLogger(__name__)


def create_app(env: str | None = None) -> Flask:
    """
    Application factory.
    Usage:
        app = create_app()                     # uses FLASK_ENV env var
        app = create_app("testing")            # explicit env
    """
    cfg = get_config(env)

    # --- Logging ---
    from app.utils.logging_setup import configure_logging

    configure_logging(cfg.LOG_LEVEL)

    # --- Flask app ---
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(cfg)

    # --- Extensions ---
    db.init_app(app)
    migrate.init_app(app, db)
    CORS(app, origins=cfg.CORS_ORIGINS, supports_credentials=True)

    # --- Security headers middleware ---
    @app.after_request
    def add_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        if not app.debug:
            response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
        return response

    # --- Error handlers ---
    from app.utils.errors import register_error_handlers

    register_error_handlers(app)
    # --- Auth ---
    from app.api.v1.auth import init_auth

    init_auth(app)

    # --- Blueprints ---
    from app.api.v1 import api_v1_bp

    app.register_blueprint(api_v1_bp, url_prefix="/api/v1")

    # --- Import models so Alembic can discover them ---
    from app import models  # noqa: F401

    logger.info("Flask app created (env=%s)", env or os.environ.get("FLASK_ENV", "development"))
    return app

