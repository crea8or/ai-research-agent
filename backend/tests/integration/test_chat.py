import json

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import URL
from sqlmodel import Session, SQLModel, create_engine

from app.database import get_session
from app.main import app
from app.models.conversation import Conversation
from app.schemas.llm import LLMResult, LLMUsage
from app.services import chat_service

PASSWORD = "StrongPassword123!"

# Two messages are stored per turn, so the seventh turn crosses the
# MAX_UNSUMMARIZED_MESSAGES threshold in chat_service.
CHAT_TURNS_UNTIL_SUMMARY = 7


def register_and_login(client, email):
    credentials = {
        "email": email,
        "password": PASSWORD,
    }

    registration = client.post("/auth/register", json=credentials)
    assert registration.status_code == 201

    login = client.post("/auth/login", json=credentials)
    assert login.status_code == 200

    return registration.json()["id"], login.json()["access_token"]


def post_chat(client, token, message, conversation_id=None):
    payload = {"message": message}

    if conversation_id is not None:
        payload["conversation_id"] = conversation_id

    return client.post(
        "/ai/chat",
        headers={"Authorization": f"Bearer {token}"},
        json=payload,
    )


def post_stream(client, token, message, conversation_id=None):
    payload = {"message": message}

    if conversation_id is not None:
        payload["conversation_id"] = conversation_id

    return client.post(
        "/ai/chat/stream",
        headers={"Authorization": f"Bearer {token}"},
        json=payload,
    )


def parse_sse(text):
    events = []

    for block in text.strip().split("\n\n"):
        event = ""
        data = ""

        for line in block.splitlines():
            if line.startswith("event:"):
                event = line.removeprefix("event:").strip()
            elif line.startswith("data:"):
                data += line.removeprefix("data:").strip()

        if data:
            events.append((event, json.loads(data)))

    return events


def llm_result(content):
    return LLMResult(
        content=content,
        usage=LLMUsage(
            prompt_tokens=10,
            completion_tokens=5,
            total_tokens=15,
        ),
    )


@pytest.mark.integration
def test_chat_creates_conversation(client, monkeypatch):
    async def mock_generate_response(history, summary=None, memories=None):
        return llm_result("RAG combines retrieval with generation.")

    monkeypatch.setattr(
        chat_service,
        "generate_response",
        mock_generate_response,
    )
    _, token = register_and_login(client, "chat@example.com")

    response = post_chat(client, token, "Explain RAG")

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

    async def mock_generate_response(history, summary=None, memories=None):
        model_requests.append(history)
        return llm_result(f"Response {len(model_requests)}")

    monkeypatch.setattr(
        chat_service,
        "generate_response",
        mock_generate_response,
    )
    _, token = register_and_login(client, "history@example.com")

    first_response = post_chat(client, token, "First question")
    second_response = post_chat(
        client,
        token,
        "Follow-up question",
        first_response.json()["conversation_id"],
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
    async def fail_to_generate(history, summary=None, memories=None):
        raise RuntimeError("internal Ollama connection details")

    monkeypatch.setattr(
        chat_service,
        "generate_response",
        fail_to_generate,
    )
    _, token = register_and_login(client, "ollama-error@example.com")

    response = post_chat(client, token, "Explain RAG")

    assert response.status_code == 502
    assert response.json() == {"detail": "AI generation failed"}


@pytest.mark.integration
def test_older_messages_are_excluded_after_summarization(client, monkeypatch):
    model_requests = []

    async def mock_generate_response(history, summary=None, memories=None):
        model_requests.append({"history": history, "summary": summary})
        return llm_result(f"Response {len(model_requests)}")

    async def mock_summarize_conversation(messages, previous_summary=None):
        return "Summary of earlier turns"

    monkeypatch.setattr(
        chat_service,
        "generate_response",
        mock_generate_response,
    )
    monkeypatch.setattr(
        chat_service,
        "summarize_conversation",
        mock_summarize_conversation,
    )
    _, token = register_and_login(client, "summarized@example.com")

    conversation_id = None

    for turn in range(1, CHAT_TURNS_UNTIL_SUMMARY + 1):
        response = post_chat(client, token, f"Question {turn}", conversation_id)
        assert response.status_code == 200
        conversation_id = response.json()["conversation_id"]

    assert model_requests[-1]["summary"] == "Summary of earlier turns"
    assert model_requests[-1]["history"] == [
        {"role": "user", "content": "Question 5"},
        {"role": "assistant", "content": "Response 5"},
        {"role": "user", "content": "Question 6"},
        {"role": "assistant", "content": "Response 6"},
        {"role": "user", "content": "Question 7"},
    ]


@pytest.mark.integration
def test_previous_summaries_are_preserved_during_resummarization(
    client,
    monkeypatch,
):
    summary_requests = []
    model_requests = []

    async def mock_generate_response(history, summary=None, memories=None):
        model_requests.append({"summary": summary})
        return llm_result("Answer")

    async def mock_summarize_conversation(messages, previous_summary=None):
        summary_requests.append(
            {"messages": messages, "previous_summary": previous_summary}
        )
        return f"Summary {len(summary_requests)}"

    monkeypatch.setattr(
        chat_service,
        "generate_response",
        mock_generate_response,
    )
    monkeypatch.setattr(
        chat_service,
        "summarize_conversation",
        mock_summarize_conversation,
    )
    _, token = register_and_login(client, "resummarize@example.com")

    conversation_id = None

    for turn in range(1, 12):
        response = post_chat(client, token, f"Question {turn}", conversation_id)
        assert response.status_code == 200
        conversation_id = response.json()["conversation_id"]

    assert summary_requests[0]["previous_summary"] is None
    assert summary_requests[1]["previous_summary"] == "Summary 1"
    assert summary_requests[1]["messages"][0] == {
        "role": "user",
        "content": "Question 5",
    }
    assert model_requests[-1]["summary"] == "Summary 2"


@pytest.mark.integration
def test_conversation_summary_survives_application_restart(
    tmp_path,
    monkeypatch,
):
    database_url = URL.create(
        "sqlite",
        database=str(tmp_path / "summary.db"),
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

    summaries = []

    async def mock_generate_response(history, summary=None, memories=None):
        summaries.append(summary)
        return llm_result("This answer should persist.")

    async def mock_summarize_conversation(messages, previous_summary=None):
        return "Persisted summary"

    monkeypatch.setattr(
        chat_service,
        "generate_response",
        mock_generate_response,
    )
    monkeypatch.setattr(
        chat_service,
        "summarize_conversation",
        mock_summarize_conversation,
    )

    credentials = {
        "email": "summary@example.com",
        "password": PASSWORD,
    }

    try:
        with TestClient(app) as initial_client:
            registration = initial_client.post(
                "/auth/register",
                json=credentials,
            )
            assert registration.status_code == 201

            login = initial_client.post("/auth/login", json=credentials)
            token = login.json()["access_token"]

            conversation_id = None

            for turn in range(1, CHAT_TURNS_UNTIL_SUMMARY + 1):
                response = post_chat(
                    initial_client, token, f"Question {turn}", conversation_id
                )
                assert response.status_code == 200
                conversation_id = response.json()["conversation_id"]

        engine.dispose()
        engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False},
        )

        with TestClient(app) as restarted_client:
            login = restarted_client.post("/auth/login", json=credentials)
            token = login.json()["access_token"]
            response = post_chat(
                restarted_client, token, "After restart", conversation_id
            )

        assert response.status_code == 200
        assert summaries[-1] == "Persisted summary"
    finally:
        app.dependency_overrides.pop(get_session, None)
        engine.dispose()


@pytest.mark.integration
def test_conversation_messages_persist_after_application_restart(
    tmp_path,
    monkeypatch,
):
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
        "password": PASSWORD,
    }

    async def mock_generate_response(history, summary=None, memories=None):
        return llm_result("This answer should persist.")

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
            chat_response = post_chat(
                initial_client, token, "Remember this conversation"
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


@pytest.mark.integration
def test_stream_chat_requires_auth(client):
    response = client.post(
        "/ai/chat/stream",
        json={"message": "Say hello"},
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"

    invalid_response = client.post(
        "/ai/chat/stream",
        headers={"Authorization": "Bearer not-a-valid-token"},
        json={"message": "Say hello"},
    )

    assert invalid_response.status_code == 401


@pytest.mark.integration
def test_stream_chat_invalid_conversation_returns_sse_error(client):
    _, token = register_and_login(client, "stream-missing@example.com")

    response = post_stream(
        client,
        token,
        "Continue this conversation",
        conversation_id=999999,
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")

    events = parse_sse(response.text)
    assert events[-1][0] == "error"
    assert events[-1][1]["message"] == "Conversation not found"

    conversations = client.get(
        "/ai/conversations",
        headers={"Authorization": f"Bearer {token}"},
    ).json()
    assert conversations == []


@pytest.mark.integration
def test_stream_chat_cannot_use_another_users_conversation(
    client,
    db_session,
):
    owner_id, _ = register_and_login(client, "stream-owner@example.com")
    _, other_token = register_and_login(client, "stream-other@example.com")

    conversation = Conversation(
        user_id=owner_id,
        title="Private conversation",
    )
    db_session.add(conversation)
    db_session.commit()
    db_session.refresh(conversation)

    response = post_stream(
        client,
        other_token,
        "Continue this conversation",
        conversation_id=conversation.id,
    )

    assert response.status_code == 200
    events = parse_sse(response.text)
    assert events[-1][0] == "error"
    assert events[-1][1]["message"] == "Conversation not found"

    messages_response = client.get(
        f"/ai/conversations/{conversation.id}/messages",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert messages_response.status_code == 404


@pytest.mark.integration
def test_stream_chat_ollama_failure_returns_error_event(client, monkeypatch):
    async def failing_stream_response(
        history,
        summary=None,
        memories=None,
    ):
        raise httpx.ConnectError("Connection refused")
        yield

    monkeypatch.setattr(
        "app.services.streaming_chat_service.stream_response",
        failing_stream_response,
    )
    _, token = register_and_login(client, "stream-ollama@example.com")

    response = post_stream(client, token, "Say hello")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")

    events = parse_sse(response.text)
    assert events[-1][0] == "error"
    assert events[-1][1]["message"] == "AI generation failed"

    conversations = client.get(
        "/ai/conversations",
        headers={"Authorization": f"Bearer {token}"},
    ).json()
    assert len(conversations) == 1

    messages = client.get(
        f"/ai/conversations/{conversations[0]['id']}/messages",
        headers={"Authorization": f"Bearer {token}"},
    ).json()
    assert [message["role"] for message in messages] == ["user"]


@pytest.mark.integration
def test_stream_chat_persists_message_and_reports_usage(client, monkeypatch):
    async def mock_stream_response(
        history,
        summary=None,
        memories=None,
    ):
        yield {"type": "token", "content": "Hello"}
        yield {"type": "token", "content": " World"}
        yield {
            "type": "usage",
            "prompt_tokens": 10,
            "completion_tokens": 2,
        }

    monkeypatch.setattr(
        "app.services.streaming_chat_service.stream_response",
        mock_stream_response,
    )
    _, token = register_and_login(client, "stream-ok@example.com")

    response = post_stream(client, token, "Say hello")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")

    events = parse_sse(response.text)
    assert [event for event, _ in events] == [
        "token",
        "token",
        "usage",
        "done",
    ]
    assert (
        "".join(data["content"] for event, data in events if event == "token")
        == "Hello World"
    )

    done = events[-1][1]
    assert done["conversation_id"] is not None
    assert done["prompt_tokens"] == 10
    assert done["completion_tokens"] == 2
    assert done["total_tokens"] == 12

    messages = client.get(
        f"/ai/conversations/{done['conversation_id']}/messages",
        headers={"Authorization": f"Bearer {token}"},
    ).json()
    assert [(message["role"], message["content"]) for message in messages] == [
        ("user", "Say hello"),
        ("assistant", "Hello World"),
    ]


@pytest.mark.integration
def test_stream_chat_missing_usage_is_not_saved(client, monkeypatch):
    async def incomplete_stream_response(
        history,
        summary=None,
        memories=None,
    ):
        yield {"type": "token", "content": "Partial answer"}

    monkeypatch.setattr(
        "app.services.streaming_chat_service.stream_response",
        incomplete_stream_response,
    )
    _, token = register_and_login(client, "stream-incomplete@example.com")

    response = post_stream(client, token, "Say hello")

    assert response.status_code == 200
    events = parse_sse(response.text)
    assert events[-1][0] == "error"
    assert events[-1][1]["message"] == "AI generation failed"

    conversations = client.get(
        "/ai/conversations",
        headers={"Authorization": f"Bearer {token}"},
    ).json()
    messages = client.get(
        f"/ai/conversations/{conversations[0]['id']}/messages",
        headers={"Authorization": f"Bearer {token}"},
    ).json()
    assert [message["role"] for message in messages] == ["user"]


@pytest.mark.integration
def test_stream_chat_midstream_failure_is_not_saved(client, monkeypatch):
    async def failing_stream_response(
        history,
        summary=None,
        memories=None,
    ):
        yield {"type": "token", "content": "Partial answer"}
        raise RuntimeError("Ollama stream failed")

    monkeypatch.setattr(
        "app.services.streaming_chat_service.stream_response",
        failing_stream_response,
    )
    _, token = register_and_login(client, "stream-midstream@example.com")

    response = post_stream(client, token, "Say hello")

    assert response.status_code == 200
    events = parse_sse(response.text)
    assert events[-1][0] == "error"
    assert events[-1][1]["message"] == "AI generation failed"

    conversations = client.get(
        "/ai/conversations",
        headers={"Authorization": f"Bearer {token}"},
    ).json()
    messages = client.get(
        f"/ai/conversations/{conversations[0]['id']}/messages",
        headers={"Authorization": f"Bearer {token}"},
    ).json()
    assert [message["role"] for message in messages] == ["user"]
