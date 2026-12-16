import pytest

from app.schemas.llm import LLMResult, LLMUsage
from app.services import chat_service, metrics_service
from app.services.health_service import DatabaseCheckResult, LLMCheckResult

PASSWORD = "StrongPassword123!"
CHAT_TURNS_UNTIL_SUMMARY = 7


@pytest.fixture(autouse=True)
def reset_metrics():
    metrics_service.reset_metrics()
    yield
    metrics_service.reset_metrics()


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


def post_chat(client, token, message, conversation_id=None):
    payload = {"message": message}

    if conversation_id is not None:
        payload["conversation_id"] = conversation_id

    return client.post("/ai/chat", headers=auth_headers(token), json=payload)


def post_stream(client, token, message):
    return client.post(
        "/ai/chat/stream",
        headers=auth_headers(token),
        json={"message": message},
    )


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
    assert response.json()["status"] == "healthy"
    assert response.json()["database"] == "connected"
    assert response.json()["latency_ms"] >= 0


@pytest.mark.integration
def test_database_health_failure_returns_503(client, monkeypatch):
    monkeypatch.setattr(
        "app.routes.check_database_connection",
        lambda session: DatabaseCheckResult(connected=False, latency_ms=1.5),
    )

    response = client.get("/health/database")

    assert response.status_code == 503
    assert response.json() == {
        "status": "unhealthy",
        "database": "disconnected",
        "latency_ms": 1.5,
    }


@pytest.mark.integration
def test_llm_health_reports_available_model(client, monkeypatch):
    async def fake_check_llm_health():
        return LLMCheckResult(
            reachable=True,
            model_available=True,
            model="llama3.2:1b",
            latency_ms=12.4,
        )

    monkeypatch.setattr("app.routes.check_llm_health", fake_check_llm_health)

    response = client.get("/health/llm")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "ollama": "connected",
        "model": "llama3.2:1b",
        "model_available": True,
        "latency_ms": 12.4,
    }


@pytest.mark.integration
def test_llm_health_reports_missing_model(client, monkeypatch):
    async def fake_check_llm_health():
        return LLMCheckResult(
            reachable=True,
            model_available=False,
            model="llama3.2:1b",
            latency_ms=8.0,
        )

    monkeypatch.setattr("app.routes.check_llm_health", fake_check_llm_health)

    response = client.get("/health/llm")

    assert response.status_code == 503
    assert response.json()["status"] == "unhealthy"
    assert response.json()["ollama"] == "connected"
    assert response.json()["model_available"] is False


@pytest.mark.integration
def test_llm_health_reports_unreachable_ollama(client, monkeypatch):
    async def fake_check_llm_health():
        return LLMCheckResult(
            reachable=False,
            model_available=False,
            model="llama3.2:1b",
            latency_ms=5000.0,
        )

    monkeypatch.setattr("app.routes.check_llm_health", fake_check_llm_health)

    response = client.get("/health/llm")

    assert response.status_code == 503
    assert response.json()["status"] == "unhealthy"
    assert response.json()["ollama"] == "unreachable"
    assert response.json()["model_available"] is False


@pytest.mark.integration
def test_overview_reports_application_counts_and_chat_metrics(client, monkeypatch):
    async def mock_generate_response(history, summary=None, memories=None):
        return llm_result("Answer")

    monkeypatch.setattr(
        chat_service,
        "generate_response",
        mock_generate_response,
    )
    token = register_and_login(client, "overview@example.com")

    chat_response = post_chat(client, token, "Hello")
    assert chat_response.status_code == 200

    response = client.get("/health/overview")

    assert response.status_code == 200
    body = response.json()

    application = body["application"]
    assert application["status"] == "healthy"
    assert application["name"]
    assert application["version"]
    assert application["environment"]
    assert application["python_version"]
    assert application["uptime_seconds"] >= 0

    assert body["counts"] == {
        "users": 1,
        "conversations": 1,
        "messages": 2,
        "memories": 0,
    }

    metrics = body["llm_metrics"]
    assert metrics["chat_requests"] == 1
    assert metrics["chat_errors"] == 0
    assert metrics["average_latency_ms"] >= 0
    assert metrics["prompt_tokens"] == 10
    assert metrics["completion_tokens"] == 5
    assert metrics["total_tokens"] == 15
    assert metrics["summarization_failures"] == 0


@pytest.mark.integration
def test_overview_counts_failed_chats(client, monkeypatch):
    async def failing_generate_response(history, summary=None, memories=None):
        raise RuntimeError("Ollama is down")

    monkeypatch.setattr(
        chat_service,
        "generate_response",
        failing_generate_response,
    )
    token = register_and_login(client, "overview-fail@example.com")

    chat_response = post_chat(client, token, "Hello")
    assert chat_response.status_code == 502

    metrics = client.get("/health/overview").json()["llm_metrics"]

    assert metrics["chat_requests"] == 1
    assert metrics["chat_errors"] == 1
    assert metrics["average_latency_ms"] >= 0
    assert metrics["prompt_tokens"] == 0
    assert metrics["completion_tokens"] == 0
    assert metrics["total_tokens"] == 0


@pytest.mark.integration
def test_overview_counts_summarization_failures(client, monkeypatch):
    async def mock_generate_response(history, summary=None, memories=None):
        return llm_result("Answer")

    async def failing_summarize(messages, previous_summary=None):
        raise RuntimeError("Summarization unavailable")

    monkeypatch.setattr(
        chat_service,
        "generate_response",
        mock_generate_response,
    )
    monkeypatch.setattr(
        chat_service,
        "summarize_conversation",
        failing_summarize,
    )
    token = register_and_login(client, "overview-summary@example.com")

    conversation_id = None

    for turn in range(1, CHAT_TURNS_UNTIL_SUMMARY + 1):
        response = post_chat(client, token, f"Question {turn}", conversation_id)
        assert response.status_code == 200
        conversation_id = response.json()["conversation_id"]

    body = client.get("/health/overview").json()

    assert body["counts"]["conversations"] == 1
    assert body["counts"]["messages"] == CHAT_TURNS_UNTIL_SUMMARY * 2
    assert body["llm_metrics"]["chat_requests"] == CHAT_TURNS_UNTIL_SUMMARY
    assert body["llm_metrics"]["chat_errors"] == 0
    assert body["llm_metrics"]["summarization_failures"] == 1


@pytest.mark.integration
def test_overview_reports_streaming_chat_metrics(client, monkeypatch):
    async def mock_stream_response(history, summary=None, memories=None):
        yield {"type": "token", "content": "Hi"}
        yield {
            "type": "usage",
            "prompt_tokens": 4,
            "completion_tokens": 1,
        }

    monkeypatch.setattr(
        "app.services.streaming_chat_service.stream_response",
        mock_stream_response,
    )
    token = register_and_login(client, "overview-stream@example.com")

    response = post_stream(client, token, "Say hello")
    assert response.status_code == 200

    metrics = client.get("/health/overview").json()["llm_metrics"]

    assert metrics["chat_requests"] == 1
    assert metrics["chat_errors"] == 0
    assert metrics["prompt_tokens"] == 4
    assert metrics["completion_tokens"] == 1
    assert metrics["total_tokens"] == 5


@pytest.mark.integration
def test_overview_counts_streaming_errors(client, monkeypatch):
    async def failing_stream_response(history, summary=None, memories=None):
        raise RuntimeError("Ollama stream failed")
        yield

    monkeypatch.setattr(
        "app.services.streaming_chat_service.stream_response",
        failing_stream_response,
    )
    token = register_and_login(client, "overview-stream-fail@example.com")

    response = post_stream(client, token, "Say hello")
    assert response.status_code == 200

    metrics = client.get("/health/overview").json()["llm_metrics"]

    assert metrics["chat_requests"] == 1
    assert metrics["chat_errors"] == 1
    assert metrics["total_tokens"] == 0


@pytest.mark.integration
def test_overview_returns_503_when_database_unavailable(client, monkeypatch):
    def failing_counts(session):
        raise RuntimeError("Database is down")

    monkeypatch.setattr("app.routes.get_table_counts", failing_counts)

    response = client.get("/health/overview")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}
