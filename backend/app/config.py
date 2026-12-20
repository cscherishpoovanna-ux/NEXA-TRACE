"""
backend/app/config.py
Configuration classes for the Flask application.
All sensitive values are loaded from environment variables — never hardcoded.
"""

import os
from pathlib import Path

# Root of the backend directory
BASE_DIR = Path(__file__).resolve().parent.parent


class BaseConfig:
    """Shared defaults across all environments."""

    # Flask
    SECRET_KEY: str = os.environ.get("SECRET_KEY", "dev-only-insecure-key-change-me")
    JSON_SORT_KEYS: bool = False

    # MFA
    MFA_ENABLED: bool = os.environ.get("MFA_ENABLED", "false").lower() == "true"

    # Registration
    REQUIRE_ROSTER_CHECK: bool = os.environ.get("REQUIRE_ROSTER_CHECK", "false").lower() == "true"
    ALLOW_DIRECT_REGISTRATION: bool = os.environ.get("ALLOW_DIRECT_REGISTRATION", "false").lower() == "true"
    ALLOWED_EMAIL_DOMAINS: list[str] = []

    # E2E Testing
    E2E_MODE: bool = os.environ.get("E2E", "0") == "1"

    # SQLAlchemy
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False
    SQLALCHEMY_ENGINE_OPTIONS: dict = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }

    # CORS
    CORS_ORIGINS: list[str] = [
        o.strip()
        for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",")
        if o.strip()
    ]

    # Upload
    UPLOAD_DIR: str = os.environ.get("UPLOAD_DIR", str(BASE_DIR / "uploads"))
    MAX_CONTENT_LENGTH: int = int(os.environ.get("MAX_UPLOAD_MB", "10")) * 1024 * 1024

    # Logging
    LOG_LEVEL: str = os.environ.get("LOG_LEVEL", "DEBUG")

    @classmethod
    def _build_database_url(cls) -> str:
        """Build the MySQL connection URL from individual env vars if DATABASE_URL is not set."""
        url = os.environ.get("DATABASE_URL")
        if url:
            return url
        host = os.environ.get("MYSQL_HOST", "localhost")
        port = os.environ.get("MYSQL_PORT", "3306")
        db = os.environ.get("MYSQL_DB", "lostfound")
        user = os.environ.get("MYSQL_USER", "lostfound_user")
        password = os.environ.get("MYSQL_PASSWORD", "")
        return f"mysql+pymysql://{user}:{password}@{host}:{port}/{db}"

    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:  # noqa: N802
        return self._build_database_url()


class DevelopmentConfig(BaseConfig):
    DEBUG: bool = True
    TESTING: bool = False

    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        return self._build_database_url()


class TestingConfig(BaseConfig):
    DEBUG: bool = True
    TESTING: bool = True
    # Use an in-memory SQLite for unit tests (no MySQL required for tests)
    SQLALCHEMY_DATABASE_URI: str = "sqlite:///:memory:"
    WTF_CSRF_ENABLED: bool = False
    # Disable rate limiting during tests
    RATE_LIMIT_ENABLED: bool = False


class ProductionConfig(BaseConfig):
    DEBUG: bool = False
    TESTING: bool = False
    LOG_LEVEL: str = os.environ.get("LOG_LEVEL", "INFO")
    RATE_LIMIT_ENABLED: bool = True

    @property
    def SQLALCHEMY_DATABASE_URI(self) -> str:
        return self._build_database_url()


_CONFIG_MAP: dict[str, type[BaseConfig]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(env: str | None = None) -> BaseConfig:
    """Return the config object for the given environment name."""
    if env is None:
        env = os.environ.get("FLASK_ENV", "development")
    cfg_class = _CONFIG_MAP.get(env, DevelopmentConfig)
    return cfg_class()

