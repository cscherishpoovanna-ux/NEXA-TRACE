"""
tests/test_seed_data.py
Tests for seed_data.py validation functionality.
"""

import pytest
import sys
import os


def test_validate_superadmin_email_unset(monkeypatch):
    """Test that validate_superadmin_email exits when BOOTSTRAP_SUPERADMIN_EMAIL is unset."""
    monkeypatch.delenv("BOOTSTRAP_SUPERADMIN_EMAIL", raising=False)

    # Patch sys.exit to capture the exit instead of actually exiting
    exit_code = []
    original_exit = sys.exit
    def mock_exit(code):
        exit_code.append(code)
        raise SystemExit(code)

    monkeypatch.setattr(sys, 'exit', mock_exit)

    # Import the function (it's defined in seed_data.py)
    from seed_data import validate_superadmin_email

    with pytest.raises(SystemExit) as exc_info:
        validate_superadmin_email()

    assert exc_info.value.code == 1


def test_validate_superadmin_email_is_change_me(monkeypatch):
    """Test that validate_superadmin_email exits when BOOTSTRAP_SUPERADMIN_EMAIL is 'CHANGE_ME'."""
    monkeypatch.setenv("BOOTSTRAP_SUPERADMIN_EMAIL", "CHANGE_ME")

    from seed_data import validate_superadmin_email

    with pytest.raises(SystemExit) as exc_info:
        validate_superadmin_email()

    assert exc_info.value.code == 1


def test_validate_superadmin_email_invalid_email(monkeypatch):
    """Test that validate_superadmin_email exits when BOOTSTRAP_SUPERADMIN_EMAIL is invalid."""
    monkeypatch.setenv("BOOTSTRAP_SUPERADMIN_EMAIL", "not-an-email")

    from seed_data import validate_superadmin_email

    with pytest.raises(SystemExit) as exc_info:
        validate_superadmin_email()

    assert exc_info.value.code == 1


def test_validate_superadmin_email_valid_email(monkeypatch):
    """Test that validate_superadmin_email returns valid email when set correctly."""
    monkeypatch.setenv("BOOTSTRAP_SUPERADMIN_EMAIL", "admin@test.kit.edu.in")

    from seed_data import validate_superadmin_email

    result = validate_superadmin_email()
    assert result == "admin@test.kit.edu.in"


def test_validate_superadmin_email_no_secret_leak(monkeypatch, capsys):
    """Test that validation error messages don't leak any secrets."""
    monkeypatch.delenv("BOOTSTRAP_SUPERADMIN_EMAIL", raising=False)
    monkeypatch.setenv("BOOTSTRAP_SUPERADMIN_PASSWORD", "SecretPassword123!")

    from seed_data import validate_superadmin_email

    with pytest.raises(SystemExit):
        validate_superadmin_email()

    captured = capsys.readouterr()
    output = captured.out + captured.err

    # Ensure NO passwords or secrets appear in output
    assert "SecretPassword123!" not in output
    assert "Password" not in output
    assert "SECRET" not in output.upper()


@pytest.mark.parametrize("email,should_pass", [
    ("admin@kit.edu.in", True),
    ("user@example.com", True),
    ("first.last@university.org", True),
    ("user+tag@domain.co.uk", True),
    ("not-an-email", False),
    ("@missing-local.org", False),
    ("missing-at-sign.edu", False),
    ("spaces in@email.com", False),
    ("", False),
])
def test_validate_superadmin_email_various_formats(monkeypatch, email, should_pass):
    """Test validate_superadmin_email with various email formats."""
    if email:
        monkeypatch.setenv("BOOTSTRAP_SUPERADMIN_EMAIL", email)
    else:
        monkeypatch.delenv("BOOTSTRAP_SUPERADMIN_EMAIL", raising=False)

    from seed_data import validate_superadmin_email

    if should_pass:
        result = validate_superadmin_email()
        assert result == email
    else:
        with pytest.raises(SystemExit) as exc_info:
            validate_superadmin_email()
        assert exc_info.value.code == 1