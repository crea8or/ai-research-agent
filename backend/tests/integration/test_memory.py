import pytest

PASSWORD = "StrongPassword123!"


def register_and_login(client, email):
    credentials = {
        "email": email,
        "password": PASSWORD,
    }

    registration = client.post("/auth/register", json=credentials)
    assert registration.status_code == 201

    login = client.post("/auth/login", json=credentials)
    assert login.status_code == 200

    return login.json()["access_token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def create_memory(client, token, content, memory_type="fact"):
    response = client.post(
        "/ai/memories",
        headers=auth_headers(token),
        json={"content": content, "memory_type": memory_type},
    )
    assert response.status_code == 201

    return response.json()


@pytest.mark.integration
def test_user_cannot_read_another_users_memories(client):
    owner_token = register_and_login(client, "memory-owner@example.com")
    other_token = register_and_login(client, "memory-other@example.com")

    create_memory(client, owner_token, "The owner prefers Python.")

    owner_response = client.get("/ai/memories", headers=auth_headers(owner_token))
    other_response = client.get("/ai/memories", headers=auth_headers(other_token))

    assert owner_response.status_code == 200
    assert [memory["content"] for memory in owner_response.json()] == [
        "The owner prefers Python."
    ]
    assert other_response.status_code == 200
    assert other_response.json() == []


@pytest.mark.integration
def test_user_cannot_delete_another_users_memories(client):
    owner_token = register_and_login(client, "delete-owner@example.com")
    other_token = register_and_login(client, "delete-other@example.com")

    memory = create_memory(client, owner_token, "The owner works on an AI agent.")

    forbidden_delete = client.delete(
        f"/ai/memories/{memory['id']}",
        headers=auth_headers(other_token),
    )
    owner_response = client.get("/ai/memories", headers=auth_headers(owner_token))

    assert forbidden_delete.status_code == 404
    assert [item["id"] for item in owner_response.json()] == [memory["id"]]

    owner_delete = client.delete(
        f"/ai/memories/{memory['id']}",
        headers=auth_headers(owner_token),
    )
    empty_response = client.get("/ai/memories", headers=auth_headers(owner_token))

    assert owner_delete.status_code == 204
    assert empty_response.json() == []
