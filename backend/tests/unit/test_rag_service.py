import pytest

from app.services import rag_service


@pytest.mark.unit
@pytest.mark.skip(
    reason="Requires asyncio plugin; ensure running from backend/tests/unit/ directory"
)
async def test_generate_rag_response(monkeypatch):

    async def mock_retrieve(**kwargs):
        return [
            {
                "document_id": "doc-001",
                "metadata": {
                    "page": 1,
                    "filename": "rag.txt",
                },
                "content": "RAG combines retrieval and generation.",
                "similarity": 0.91,
            }
        ]

    async def mock_generate(messages):
        return type(
            "Response",
            (),
            {"content": "RAG combines retrieval and generation. [R1]"},
        )()

    monkeypatch.setattr(
        rag_service,
        "retrieve_context",
        mock_retrieve,
    )

    monkeypatch.setattr(
        rag_service,
        "generate_response",
        mock_generate,
    )

    result = await rag_service.generate_rag_response(
        session=None,
        user_id=1,
        question="What is RAG?",
    )

    assert "RAG combines retrieval" in result["answer"]
    assert len(result["sources"]) == 1
    assert result["sources"][0]["reference"] == "R1"
    assert result["sources"][0]["page"] == 1


@pytest.mark.unit
@pytest.mark.skip(
    reason="Requires asyncio plugin; ensure running from backend/tests/unit/ directory"
)
async def test_no_relevant_context(monkeypatch):

    async def mock_retrieve(**kwargs):
        return []

    monkeypatch.setattr(
        rag_service,
        "retrieve_context",
        mock_retrieve,
    )

    result = await rag_service.generate_rag_response(
        session=None,
        user_id=1,
        question="What is RAG?",
    )

    assert result["sources"] == []
    assert "couldn't find relevant information" in result["answer"]
