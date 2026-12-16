import asyncio

import httpx
import pytest

from app.services import health_service


class BrokenSession:
    def exec(self, statement):
        raise RuntimeError("Database unavailable")


REAL_ASYNC_CLIENT = httpx.AsyncClient


def mock_async_client(handler):
    transport = httpx.MockTransport(handler)

    def factory(*args, **kwargs):
        return REAL_ASYNC_CLIENT(transport=transport)

    return factory


@pytest.mark.unit
def test_check_database_connection_success(db_session):
    result = health_service.check_database_connection(db_session)

    assert result.connected is True
    assert result.latency_ms >= 0


@pytest.mark.unit
def test_check_database_connection_failure():
    result = health_service.check_database_connection(BrokenSession())

    assert result.connected is False
    assert result.latency_ms >= 0


@pytest.mark.unit
def test_model_is_available():
    assert health_service._model_is_available(
        "llama3.2:1b",
        ["llama3.2:1b"],
    )
    assert health_service._model_is_available(
        "llama3.2",
        ["llama3.2:latest"],
    )
    assert not health_service._model_is_available(
        "llama3.2:1b",
        ["mistral:latest"],
    )


@pytest.mark.unit
def test_check_llm_health_reports_available_model(monkeypatch):
    def handler(request):
        assert request.url.path == "/api/tags"
        return httpx.Response(200, json={"models": [{"name": "llama3.2:1b"}]})

    monkeypatch.setattr(
        health_service.httpx,
        "AsyncClient",
        mock_async_client(handler),
    )

    result = asyncio.run(health_service.check_llm_health())

    assert result.reachable is True
    assert result.model_available is True
    assert result.model == "llama3.2:1b"
    assert result.latency_ms >= 0


@pytest.mark.unit
def test_check_llm_health_reports_missing_model(monkeypatch):
    def handler(request):
        return httpx.Response(200, json={"models": [{"name": "mistral:latest"}]})

    monkeypatch.setattr(
        health_service.httpx,
        "AsyncClient",
        mock_async_client(handler),
    )

    result = asyncio.run(health_service.check_llm_health())

    assert result.reachable is True
    assert result.model_available is False


@pytest.mark.unit
def test_check_llm_health_reports_unreachable_ollama(monkeypatch):
    def handler(request):
        raise httpx.ConnectError("Connection refused", request=request)

    monkeypatch.setattr(
        health_service.httpx,
        "AsyncClient",
        mock_async_client(handler),
    )

    result = asyncio.run(health_service.check_llm_health())

    assert result.reachable is False
    assert result.model_available is False
    assert result.latency_ms >= 0


@pytest.mark.unit
def test_check_llm_health_handles_malformed_payload(monkeypatch):
    def handler(request):
        return httpx.Response(200, json={"models": "not-a-list"})

    monkeypatch.setattr(
        health_service.httpx,
        "AsyncClient",
        mock_async_client(handler),
    )

    result = asyncio.run(health_service.check_llm_health())

    assert result.reachable is True
    assert result.model_available is False
