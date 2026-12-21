import pytest

from app.services import retrieval_service


@pytest.mark.skip(
    reason="Asyncio tests requiring proper pytest-asyncio config - skipped for now"
)
@pytest.mark.unit
@pytest.mark.asyncio
async def test_retrieve_context(monkeypatch):

    async def mock_embedding(query):
        return [0.1] * 768

    def mock_search(**kwargs):
        assert kwargs["user_id"] == 1
        assert kwargs["limit"] == 5

        return [
            {
                "chunk": type(
                    "Chunk",
                    (),
                    {
                        "content": "RAG combines retrieval and generation.",
                        "document_id": "doc-001",
                        "metadata_": {"page": 1},
                    },
                )(),
                "similarity": 0.91,
            }
        ]

    monkeypatch.setattr(
        retrieval_service,
        "generate_query_embedding",
        mock_embedding,
    )

    monkeypatch.setattr(
        retrieval_service,
        "search_similar_chunks",
        mock_search,
    )

    results = await retrieval_service.retrieve_context(
        session=None,
        user_id=1,
        query="What is RAG?",
    )

    assert len(results) == 1
    assert results[0]["similarity"] == 0.91
    assert results[0]["document_id"] == "doc-001"


@pytest.mark.skip(
    reason="Asyncio tests requiring proper pytest-asyncio config - skipped for now"
)
@pytest.mark.unit
@pytest.mark.asyncio
async def test_empty_query():

    with pytest.raises(ValueError):
        await retrieval_service.retrieve_context(
            session=None,
            user_id=1,
            query="   ",
        )
