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
    assert "refresh_token" not in response.json()
    assert response.cookies.get("refresh_token")
    assert "httponly" in response.headers["set-cookie"].lower()


@pytest.mark.integration
def test_refresh_rotates_token_and_rejects_reuse(client):
    client.post("/auth/register", json=USER)
    login_response = client.post("/auth/login", json=USER)
    original_refresh_token = login_response.cookies.get("refresh_token")

    refresh_response = client.post("/auth/refresh")
    rotated_refresh_token = refresh_response.cookies.get("refresh_token")

    assert refresh_response.status_code == 200
    assert refresh_response.json()["access_token"]
    assert rotated_refresh_token
    assert rotated_refresh_token != original_refresh_token

    replay_response = client.post(
        "/auth/refresh",
        cookies={"refresh_token": original_refresh_token},
    )
    assert replay_response.status_code == 401

    family_reuse_response = client.post(
        "/auth/refresh",
        cookies={"refresh_token": rotated_refresh_token},
    )
    assert family_reuse_response.status_code == 401


@pytest.mark.integration
def test_refresh_without_cookie_is_unauthorized(client):
    response = client.post("/auth/refresh")

    assert response.status_code == 401


@pytest.mark.integration
def test_logout_revokes_refresh_token(client):
    client.post("/auth/register", json=USER)
    client.post("/auth/login", json=USER)

    response = client.post("/auth/logout")

    assert response.status_code == 204
    assert client.post("/auth/refresh").status_code == 401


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
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == USER["email"]
