"""
tests/conftest.py
Shared pytest fixtures for the backend test suite.
"""

import pytest

from app import create_app, db as _db


@pytest.fixture(scope="function")
def app():
    """Create a testing Flask app (SQLite in-memory, no MySQL needed).

    Function-scoped to prevent session data leakage between tests.
    Flask-Login caches user on `g` during app_context, which persists with
    session scope and causes logins to leak between tests.
    """
    _app = create_app("testing")
    with _app.app_context():
        _db.create_all()
        yield _app
        _db.drop_all()


@pytest.fixture()
def client(app):
    """Test client bound to the testing app."""
    return app.test_client()


@pytest.fixture()
def db(app):
    """Yield the db extension; rolls back after each test."""
    yield _db
    _db.session.rollback()

