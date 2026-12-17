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
