import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import URL
from sqlmodel import Session, SQLModel, create_engine

from app.database import get_session
from app.main import app
from app.models.conversation import Conversation
from app.schemas.llm import LLMResult, LLMUsage
from app.services import chat_service


def register_and_login(client, email):
    credentials = {
        "email": email,
        "password": "StrongPassword123!",
    }

    registration = client.post("/auth/register", json=credentials)
    assert registration.status_code == 201

    login = client.post("/auth/login", json=credentials)
    assert login.status_code == 200

    return registration.json()["id"], login.json()["access_token"]


@pytest.mark.integration
def test_chat_creates_conversation(client, monkeypatch):
    async def mock_generate_response(history):
        return LLMResult(
            content="RAG combines retrieval with generation.",
            usage=LLMUsage(
                prompt_tokens=10,
                completion_tokens=6,
                total_tokens=16,
            ),
        )

    monkeypatch.setattr(
        chat_service,
        "generate_response",
        mock_generate_response,
    )
    _, token = register_and_login(client, "chat@example.com")

    response = client.post(
        "/ai/chat",
        headers={"Authorization": f"Bearer {token}"},
        json={"message": "Explain RAG"},
    )

    assert response.status_code == 200
    assert response.json()["response"] == ("RAG combines retrieval with generation.")
    assert response.json()["conversation_id"] is not None


@pytest.mark.integration
def test_chat_requires_authentication(client):
    response = client.post(
        "/ai/chat",
        json={"message": "Explain RAG"},
    )

    assert response.status_code == 401


@pytest.mark.integration
def test_user_cannot_access_another_users_conversation(
    client,
    db_session,
):
    owner_id, _ = register_and_login(client, "owner@example.com")
    _, other_user_token = register_and_login(client, "other@example.com")

    conversation = Conversation(
        user_id=owner_id,
        title="Private conversation",
    )
    db_session.add(conversation)
    db_session.commit()
    db_session.refresh(conversation)

    headers = {"Authorization": f"Bearer {other_user_token}"}
    messages_response = client.get(
        f"/ai/conversations/{conversation.id}/messages",
        headers=headers,
    )
    chat_response = client.post(
        "/ai/chat",
        headers=headers,
        json={
            "conversation_id": conversation.id,
            "message": "Continue this conversation",
        },
    )
    conversations_response = client.get(
        "/ai/conversations",
        headers=headers,
    )

    assert messages_response.status_code == 404
    assert chat_response.status_code == 404
    assert conversations_response.status_code == 200
    assert conversations_response.json() == []


@pytest.mark.integration
def test_previous_messages_are_included_in_model_request(
    client,
    monkeypatch,
):
    model_requests = []

    async def mock_generate_response(history):
        model_requests.append(history)
        return LLMResult(
            content=f"Response {len(model_requests)}",
            usage=LLMUsage(
                prompt_tokens=10,
                completion_tokens=5,
                total_tokens=15,
            ),
        )

    monkeypatch.setattr(
        chat_service,
        "generate_response",
        mock_generate_response,
    )
    _, token = register_and_login(client, "history@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    first_response = client.post(
        "/ai/chat",
        headers=headers,
        json={"message": "First question"},
    )
    second_response = client.post(
        "/ai/chat",
        headers=headers,
        json={
            "conversation_id": first_response.json()["conversation_id"],
            "message": "Follow-up question",
        },
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    assert model_requests[1] == [
        {"role": "user", "content": "First question"},
        {"role": "assistant", "content": "Response 1"},
        {"role": "user", "content": "Follow-up question"},
    ]


@pytest.mark.integration
def test_ollama_failure_returns_controlled_error(client, monkeypatch):
    async def fail_to_generate(history):
        raise RuntimeError("internal Ollama connection details")

    monkeypatch.setattr(
        chat_service,
        "generate_response",
        fail_to_generate,
    )
    _, token = register_and_login(client, "ollama-error@example.com")

    response = client.post(
        "/ai/chat",
        headers={"Authorization": f"Bearer {token}"},
        json={"message": "Explain RAG"},
    )

    assert response.status_code == 502
    assert response.json() == {"detail": "AI generation failed"}


@pytest.mark.integration
def test_conversation_messages_persist_after_application_restart(
    tmp_path,
    monkeypatch,
):
    from app.models.user import User  # noqa: F401

    database_url = URL.create(
        "sqlite",
        database=str(tmp_path / "chat.db"),
    )
    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
    )
    SQLModel.metadata.create_all(engine)

    def override_get_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session

    credentials = {
        "email": "persistent@example.com",
        "password": "StrongPassword123!",
    }

    async def mock_generate_response(history):
        return LLMResult(
            content="This answer should persist.",
            usage=LLMUsage(
                prompt_tokens=10,
                completion_tokens=5,
                total_tokens=15,
            ),
        )

    monkeypatch.setattr(
        chat_service,
        "generate_response",
        mock_generate_response,
    )

    try:
        with TestClient(app) as initial_client:
            registration = initial_client.post(
                "/auth/register",
                json=credentials,
            )
            assert registration.status_code == 201

            login = initial_client.post("/auth/login", json=credentials)
            token = login.json()["access_token"]
            chat_response = initial_client.post(
                "/ai/chat",
                headers={"Authorization": f"Bearer {token}"},
                json={"message": "Remember this conversation"},
            )
            assert chat_response.status_code == 200
            conversation_id = chat_response.json()["conversation_id"]

        engine.dispose()
        engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False},
        )

        with TestClient(app) as restarted_client:
            login = restarted_client.post("/auth/login", json=credentials)
            token = login.json()["access_token"]
            messages_response = restarted_client.get(
                f"/ai/conversations/{conversation_id}/messages",
                headers={"Authorization": f"Bearer {token}"},
            )

        assert messages_response.status_code == 200
        assert [
            (message["role"], message["content"])
            for message in messages_response.json()
        ] == [
            ("user", "Remember this conversation"),
            ("assistant", "This answer should persist."),
        ]
    finally:
        app.dependency_overrides.pop(get_session, None)
        engine.dispose()
