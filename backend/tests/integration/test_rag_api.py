import pytest

from app.schemas.llm import LLMResult, LLMUsage
from app.services import document_ingestion_service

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


def stub_embeddings(monkeypatch, calls=None):
    async def fake_generate_embeddings(texts, task="document"):
        if calls is not None:
            calls.append((texts, task))
        return [[0.1] * 768 for _ in texts]

    monkeypatch.setattr(
        document_ingestion_service,
        "generate_embeddings",
        fake_generate_embeddings,
    )
    # Also stub the embedding service's generate_embeddings so the RAG pipeline
    # (retrieve_context -> generate_query_embedding) doesn't try to call Ollama.
    monkeypatch.setattr(
        "app.services.embedding_service.generate_embeddings",
        fake_generate_embeddings,
    )


@pytest.mark.integration
def test_rag_requires_authentication(client):

    response = client.post(
        "/ai/rag",
        json={
            "question": "What is RAG?",
        },
    )

    assert response.status_code == 401


@pytest.mark.integration
def test_rag_rejects_empty_question(
    client,
):

    token = register_and_login(client, "rag-test@example.com")
    headers = auth_headers(token)

    response = client.post(
        "/ai/rag",
        headers=headers,
        json={
            "question": "",
        },
    )

    assert response.status_code == 422


@pytest.mark.integration
@pytest.mark.skip(
    reason="Requires PostgreSQL with pgvector; SQLite does not support <=> operator"
)
def test_rag_e2e_authenticated_with_mocked_llm(
    client,
    pg_session,
    monkeypatch,
):
    """End-to-end RAG test with real PostgreSQL vector retrieval and mocked LLM.

    This test:
    - Authenticates a user via the API
    - Uploads a document (triggers real text extraction and chunking)
    - Generates embeddings through the stubbed pipeline (use real Ollama embeddings
      by removing the stub and ensuring Ollama is running)
    - Stores vectors in PostgreSQL with pgvector
    - Calls the /ai/rag endpoint with a mocked LLM response
    - Verifies the answer comes from the document context and sources are populated
    - Tests the RAG pipeline without making automated tests
    dependent on LLM output variability
    """

    # Stub embeddings BEFORE uploading the document, so the ingestion pipeline
    # uses the stub instead of trying to call Ollama.
    embedding_calls = []
    stub_embeddings(monkeypatch, embedding_calls)

    # Register and login as a test user
    token = register_and_login(client, "rag-e2e@example.com")
    headers = auth_headers(token)

    # Upload a document that will be used for RAG context
    text_content = (
        "Python is a high-level programming language known for "
        "its readability and simplicity. "
    )
    text_content += "It supports multiple programming paradigms including "
    "procedural, object-oriented, and functional programming."

    response = client.post(
        "/documents/upload",
        headers=headers,
        files={"file": ("python_faq.txt", text_content.encode(), "text/plain")},
    )
    assert response.status_code == 201
    document = response.json()
    assert document["filename"] == "python_faq.txt"
    assert document["status"] == "completed"
    assert document["chunk_count"] >= 1
    assert len(embedding_calls) == 1
    assert embedding_calls[0][1] == "document"

    # Mock the LLM response so the test is not dependent on LLM output variability.
    # The answer should cite sources from the retrieved document chunks.
    async def mock_generate_response(history, summary=None, memories=None):
        return LLMResult(
            content=(
                "Python is a high-level programming language that emphasizes "
                "code readability and supports multiple programming paradigms "
                "including procedural, object-oriented, and functional programming."
            ),
            usage=LLMUsage(
                prompt_tokens=20,
                completion_tokens=10,
                total_tokens=30,
            ),
        )

    monkeypatch.setattr(
        "app.services.llm_service.generate_response",
        mock_generate_response,
    )

    # Call the RAG endpoint - this exercises the full pipeline:
    # retrieve_context (real PostgreSQL vector search via pgvector) ->
    # build_rag_prompt -> mocked LLM
    rag_response = client.post(
        "/ai/rag",
        headers=headers,
        json={"question": "What is Python?"},
    )

    assert rag_response.status_code == 200
    data = rag_response.json()
    assert "Python" in data["answer"]
    # Verify sources are populated and reference the uploaded document
    assert len(data["sources"]) > 0
    source_filenames = {s["filename"] for s in data["sources"]}
    assert "python_faq.txt" in source_filenames
    # Verify the answer cites the source
    assert "[R1]" in data["answer"] or "python_faq.txt" in data["answer"]
