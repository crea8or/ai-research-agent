import asyncio

import pytest

from app.services.embedding_service import generate_embeddings


@pytest.mark.unit
def test_generate_embeddings(monkeypatch):

    class MockResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "embeddings": [
                    [0.1] * 768,
                    [0.2] * 768,
                ]
            }

    class MockClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, url, json):
            assert json["model"] == "nomic-embed-text"
            assert len(json["input"]) == 2

            return MockResponse()

    monkeypatch.setattr(
        "app.services.embedding_service.httpx.AsyncClient",
        MockClient,
    )

    embeddings = asyncio.run(
        generate_embeddings(
            [
                "What is RAG?",
                "What are embeddings?",
            ]
        )
    )

    assert len(embeddings) == 2
    assert len(embeddings[0]) == 768


@pytest.mark.unit
def test_empty_input():

    result = asyncio.run(generate_embeddings([]))

    assert result == []


def _mock_embedding_response(monkeypatch, embeddings):
    class MockResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"embeddings": embeddings}

    class MockClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, url, json):
            return MockResponse()

    monkeypatch.setattr(
        "app.services.embedding_service.httpx.AsyncClient",
        MockClient,
    )


@pytest.mark.unit
def test_mismatched_embedding_count(monkeypatch):
    _mock_embedding_response(monkeypatch, [[0.1] * 768])

    with pytest.raises(ValueError, match="Embedding count mismatch"):
        asyncio.run(generate_embeddings(["first", "second"]))


@pytest.mark.unit
@pytest.mark.parametrize("bad_dimensions", [767, 769])
def test_invalid_embedding_dimensions(monkeypatch, bad_dimensions):
    _mock_embedding_response(monkeypatch, [[0.1] * bad_dimensions])

    with pytest.raises(ValueError, match="Unexpected embedding dimensions"):
        asyncio.run(generate_embeddings(["text"]))
