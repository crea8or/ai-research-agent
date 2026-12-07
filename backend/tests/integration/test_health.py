import pytest


@pytest.mark.integration
def test_root_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


@pytest.mark.integration
def test_application_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@pytest.mark.integration
def test_database_health(client):
    response = client.get("/health/database")

    assert response.status_code == 200
    assert response.json()["database"] == "connected"
