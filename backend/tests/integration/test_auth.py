import pytest


USER = {
    "email": "test@example.com",
    "password": "StrongPassword123!",
}


@pytest.mark.integration
def test_user_registration(client):
    response = client.post("/auth/register", json=USER)

    assert response.status_code == 201
    assert response.json()["email"] == USER["email"]
    assert "hashed_password" not in response.json()


@pytest.mark.integration
def test_duplicate_registration(client):
    client.post("/auth/register", json=USER)

    response = client.post("/auth/register", json=USER)

    assert response.status_code == 409


@pytest.mark.integration
def test_user_login(client):
    client.post("/auth/register", json=USER)

    response = client.post("/auth/login", json=USER)

    assert response.status_code == 200
    assert "access_token" in response.json()


@pytest.mark.integration
def test_invalid_login(client):
    response = client.post(
        "/auth/login",
        json={
            "email": USER["email"],
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401


@pytest.mark.integration
def test_protected_endpoint_without_token(client):
    response = client.get("/users/me")

    assert response.status_code == 401


@pytest.mark.integration
def test_protected_endpoint_with_valid_token(client):
    client.post("/auth/register", json=USER)

    login_response = client.post("/auth/login", json=USER)

    token = login_response.json()["access_token"]

    response = client.get(
        "/users/me",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 200
    assert response.json()["email"] == USER["email"]