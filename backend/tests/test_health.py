"""
tests/test_health.py
Tests for GET /api/v1/health and the error envelope format.
"""


def test_health_returns_200(client):
    """Health endpoint should return HTTP 200 when DB (SQLite in test) is available."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200


def test_health_response_body(client):
    """Health response must include status and database keys."""
    response = client.get("/api/v1/health")
    data = response.get_json()
    assert "status" in data
    assert "database" in data
    assert data["database"]["status"] == "connected"


def test_health_status_healthy(client):
    """status value must be 'healthy' when DB is reachable."""
    response = client.get("/api/v1/health")
    data = response.get_json()
    assert data["status"] == "healthy"


def test_404_error_envelope(client):
    """404 responses must use the standard error envelope."""
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    data = response.get_json()
    assert "error" in data
    assert "code" in data["error"]
    assert "message" in data["error"]


def test_error_envelope_has_code_and_message(client):
    """All error responses must include code and message keys."""
    response = client.get("/api/v1/does-not-exist-either")
    data = response.get_json()
    err = data.get("error", {})
    assert isinstance(err.get("code"), str)
    assert isinstance(err.get("message"), str)

