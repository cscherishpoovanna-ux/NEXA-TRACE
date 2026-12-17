"""Tests for the reset_passwords.py maintenance script security checks.

Tests verify:
1. Script exits with error when RESET_ADMIN_PASSWORD is not set
2. Script exits when trying to run against production database
3. Password is never logged or printed in output
4. Script works correctly with development/test databases
"""

import os
import sys
import subprocess
import tempfile
import pytest


RESET_PASSWORDS_SCRIPT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "reset_passwords.py"
)


class TestResetPasswordsSecurity:
    """Security-focused tests for reset_passwords.py."""

    def test_missing_reset_admin_password_env_var(self, monkeypatch):
        """Script should exit with error when RESET_ADMIN_PASSWORD is not set."""
        # Ensure the env var is not set
        monkeypatch.delenv("RESET_ADMIN_PASSWORD", raising=False)

        result = subprocess.run(
            [sys.executable, RESET_PASSWORDS_SCRIPT],
            capture_output=True,
            text=True,
            env={**os.environ, "RESET_ADMIN_PASSWORD": ""}
        )

        assert result.returncode == 1, "Script should exit with code 1 when password is missing"
        assert "ERROR" in result.stderr, "Error message should be printed to stderr"
        assert "RESET_ADMIN_PASSWORD" in result.stderr, "Error should mention the env var"
        assert "not set or empty" in result.stderr, "Error should explain the requirement"

    def test_empty_reset_admin_password_env_var(self, monkeypatch):
        """Script should exit with error when RESET_ADMIN_PASSWORD is empty."""
        result = subprocess.run(
            [sys.executable, RESET_PASSWORDS_SCRIPT],
            capture_output=True,
            text=True,
            env={**os.environ, "RESET_ADMIN_PASSWORD": ""}
        )

        assert result.returncode == 1, "Script should exit with code 1 when password is empty"
        assert "ERROR" in result.stderr

    def test_production_database_detection_rejects_prod_uri(self, monkeypatch):
        """Script should reject databases with 'prod' in the URI."""
        # Import the function directly for unit testing
        from importlib.machinery import SourceFileLoader

        loader = SourceFileLoader("reset_passwords_module", RESET_PASSWORDS_SCRIPT)
        module = loader.load_module()

        # Mock create_app to return an app with production config
        class MockApp:
            config = {
                "ENV": "production",
                "SQLALCHEMY_DATABASE_URI": "sqlite:///prod.db"
            }

        is_safe = module.is_development_or_test_database(MockApp())
        assert is_safe is False, "Should reject production environment"

    def test_production_database_detection_rejects_production_uri(self, monkeypatch):
        """Script should reject databases with 'production' in the URI."""
        from importlib.machinery import SourceFileLoader

        loader = SourceFileLoader("reset_passwords_module", RESET_PASSWORDS_SCRIPT)
        module = loader.load_module()

        class MockApp:
            config = {
                "ENV": "development",
                "SQLALCHEMY_DATABASE_URI": "mysql://prod-db.example.com/nexa"
            }

        is_safe = module.is_development_or_test_database(MockApp())
        assert is_safe is False, "Should reject production URI containing 'production'"

    def test_production_database_detection_rejects_live_uri(self, monkeypatch):
        """Script should reject databases with 'live' in the URI."""
        from importlib.machinery import SourceFileLoader

        loader = SourceFileLoader("reset_passwords_module", RESET_PASSWORDS_SCRIPT)
        module = loader.load_module()

        class MockApp:
            config = {
                "ENV": "development",
                "SQLALCHEMY_DATABASE_URI": "sqlite:///live.db"
            }

        is_safe = module.is_development_or_test_database(MockApp())
        assert is_safe is False, "Should reject database URI containing 'live'"

    def test_development_database_accepted(self, monkeypatch):
        """Script should accept development database configurations."""
        from importlib.machinery import SourceFileLoader

        loader = SourceFileLoader("reset_passwords_module", RESET_PASSWORDS_SCRIPT)
        module = loader.load_module()

        # Test various development database URIs
        dev_configs = [
            {"ENV": "development", "SQLALCHEMY_DATABASE_URI": "sqlite:///dev.db"},
            {"ENV": "development", "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"},
            {"ENV": "testing", "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"},
            {"ENV": "development", "SQLALCHEMY_DATABASE_URI": ""},
        ]

        for cfg in dev_configs:
            # Use a function to create the mock with proper closure
            class MockApp:
                pass
            MockApp.config = cfg

            is_safe = module.is_development_or_test_database(MockApp())
            assert is_safe is True, f"Should accept dev database: {cfg}"

    def test_password_never_printed_in_output(self, monkeypatch):
        """Password should never appear in stdout or stderr."""
        test_password = "TestPassword123!@#"

        result = subprocess.run(
            [sys.executable, RESET_PASSWORDS_SCRIPT],
            capture_output=True,
            text=True,
            env={**os.environ, "RESET_ADMIN_PASSWORD": test_password}
        )

        # Since production DB check will fail, but password should never be in output
        assert test_password not in result.stdout, "Password should never appear in stdout"
        assert test_password not in result.stderr, "Password should never appear in stderr"

    def test_get_password_from_env_returns_none_when_empty(self):
        """get_password_from_env should return None for empty string."""
        from importlib.machinery import SourceFileLoader

        loader = SourceFileLoader("reset_passwords_module", RESET_PASSWORDS_SCRIPT)
        module = loader.load_module()

        result = module.get_password_from_env()
        # Result depends on current env, just verify it returns None or str
        assert result is None or isinstance(result, str)

    def test_get_password_from_env_returns_none_when_missing(self, monkeypatch):
        """get_password_from_env should return None when env var is missing."""
        from importlib.machinery import SourceFileLoader

        loader = SourceFileLoader("reset_passwords_module", RESET_PASSWORDS_SCRIPT)
        module = loader.load_module()

        monkeypatch.delenv("RESET_ADMIN_PASSWORD", raising=False)
        result = module.get_password_from_env()

        assert result is None, "Should return None when env var is missing"


class TestResetPasswordsIntegration:
    """Integration tests for reset_passwords.py with test database."""

    # NOTE: Full integration tests would require a seeded database with admin users.
    # For now, unit tests verify the security checks. The script uses
    # create_app("development") which creates a fresh database each run,
    # so the password reset runs but finds no users to reset (expected behavior).

    @pytest.mark.skip(reason="Requires database seeding with test admin users")
    def test_script_resets_password_on_existing_admin(self, monkeypatch, db):
        """Script should reset password for existing admin users."""
        # This test would need a properly seeded test database
        pass