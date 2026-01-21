"""Tests for health endpoint."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


def test_health_endpoint_returns_200(client):
    """Test that health endpoint returns 200 OK."""
    response = client.get("/api/health")
    assert response.status_code == 200


def test_health_endpoint_returns_correct_schema(client):
    """Test that health endpoint returns expected schema."""
    response = client.get("/api/health")
    data = response.json()
    
    assert "status" in data
    assert "timestamp" in data
    assert data["status"] in ["ok", "degraded"]
    # Verify timestamp is ISO format
    assert "T" in data["timestamp"]

