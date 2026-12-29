import asyncio

import pytest
from sqlmodel import select

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.user import User
from app.services import document_ingestion_service
from app.services.document_ingestion_service import ingest_document

EMBEDDING_DIMENSIONS = 768


def make_embedding(value: float = 0.1) -> list[float]:
    return [value] * EMBEDDING_DIMENSIONS


def make_user(session, email: str) -> User:
    user = User(
        email=email,
        hashed_password="pytest-only-hashed-password",
    )
    session.add(user)
    session.commit()
    session.refresh(user)

    return user


def get_chunks(session, document_id: str) -> list[DocumentChunk]:
    statement = select(DocumentChunk).where(DocumentChunk.document_id == document_id)
    return list(session.exec(statement).all())


def stub_embeddings(monkeypatch, calls: list | None = None):
    async def fake_generate_embeddings(texts, task="document"):
        if calls is not None:
            calls.append((texts, task))
        return [make_embedding() for _ in texts]

    monkeypatch.setattr(
        document_ingestion_service,
        "generate_embeddings",
        fake_generate_embeddings,
    )


@pytest.mark.integration
def test_ingest_document_persists_chunks_and_completed_status(pg_session, monkeypatch):
    embedding_calls = []
    stub_embeddings(monkeypatch, embedding_calls)
    user = make_user(pg_session, "ingest-success@example.com")
    file_content = ("A" * 2500).encode()

    document = asyncio.run(
        ingest_document(
            session=pg_session,
            user_id=user.id,
            filename="notes.txt",
            content_type="text/plain",
            file_content=file_content,
        )
    )

    assert document.status == "completed"
    assert document.chunk_count == 3
    assert document.user_id == user.id
    assert document.filename == "notes.txt"
    assert document.file_size == len(file_content)

    stored_document = pg_session.get(Document, document.id)
    assert stored_document is not None
    assert stored_document.status == "completed"
    assert stored_document.chunk_count == 3

    chunks = get_chunks(pg_session, document.id)
    assert len(chunks) == 3
    assert len(embedding_calls) == 1
    assert embedding_calls[0][1] == "document"
    assert embedding_calls[0][0] == [chunk.content for chunk in chunks]

    for index, chunk in enumerate(chunks):
        assert chunk.user_id == user.id
        assert chunk.document_id == document.id
        # Note: last chunk is 901 due to overlap+space logic (900+1 for separator)
        expected_len = 1000 if index < 2 else 901
        assert len(chunk.content) == expected_len
        assert len(chunk.embedding) == EMBEDDING_DIMENSIONS
        # section_title is the first paragraph's text (full text for text files)
        assert chunk.metadata_ == {
            "page": 1,
            "chunk_index": index,
            "filename": "notes.txt",
            "section_title": "A" * 2500,
        }


@pytest.mark.integration
def test_ingest_pdf_document_persists_chunks_and_completed_status(
    pg_session,
    monkeypatch,
    sample_pdf_bytes,
):
    embedding_calls = []
    stub_embeddings(monkeypatch, embedding_calls)
    user = make_user(pg_session, "ingest-pdf-success@example.com")

    document = asyncio.run(
        ingest_document(
            session=pg_session,
            user_id=user.id,
            filename="sample.pdf",
            content_type="application/pdf",
            file_content=sample_pdf_bytes,
        )
    )

    assert document.status == "completed"
    assert document.chunk_count == 1
    assert document.user_id == user.id
    stored_document = pg_session.get(Document, document.id)
    assert stored_document is not None
    assert stored_document.status == "completed"
    assert stored_document.chunk_count == 1

    chunks = get_chunks(pg_session, document.id)
    assert len(chunks) == 1
    assert chunks[0].user_id == user.id
    assert chunks[0].content == "Python is a programming language."
    assert len(chunks[0].embedding) == EMBEDDING_DIMENSIONS
    assert chunks[0].metadata_ == {
        "page": 1,
        "chunk_index": 0,
        "filename": "sample.pdf",
        "section_title": "Python is a programming language.",
    }
    assert len(embedding_calls) == 1
    assert embedding_calls[0][1] == "document"


@pytest.mark.integration
def test_ingest_document_marks_failed_when_no_extractable_text(
    pg_session,
    monkeypatch,
):
    embedding_calls = []
    stub_embeddings(monkeypatch, embedding_calls)
    user = make_user(pg_session, "ingest-no-text@example.com")

    with pytest.raises(ValueError, match="No extractable text found in document"):
        asyncio.run(
            ingest_document(
                session=pg_session,
                user_id=user.id,
                filename="blank.txt",
                content_type="text/plain",
                file_content=b"   \n\n\t  ",
            )
        )

    assert embedding_calls == []
    documents = list(
        pg_session.exec(select(Document).where(Document.user_id == user.id)).all()
    )
    assert len(documents) == 1
    assert documents[0].status == "failed"
    assert documents[0].chunk_count == 0
    assert get_chunks(pg_session, documents[0].id) == []


@pytest.mark.integration
def test_ingest_document_marks_document_failed_on_extraction_error(
    pg_session,
    monkeypatch,
):
    stub_embeddings(monkeypatch)
    user = make_user(pg_session, "ingest-extract-fail@example.com")

    with pytest.raises(ValueError, match="not a valid PDF"):
        asyncio.run(
            ingest_document(
                session=pg_session,
                user_id=user.id,
                filename="broken.pdf",
                content_type="application/pdf",
                file_content=b"not a real pdf",
            )
        )

    documents = list(
        pg_session.exec(select(Document).where(Document.user_id == user.id)).all()
    )
    assert len(documents) == 1
    assert documents[0].status == "failed"
    assert documents[0].chunk_count == 0
    assert get_chunks(pg_session, documents[0].id) == []


@pytest.mark.integration
def test_ingest_document_marks_document_failed_on_embedding_error(
    pg_session,
    monkeypatch,
):
    async def failing_generate_embeddings(texts, task="document"):
        raise RuntimeError("embedding service unavailable")

    monkeypatch.setattr(
        document_ingestion_service,
        "generate_embeddings",
        failing_generate_embeddings,
    )
    user = make_user(pg_session, "ingest-embed-fail@example.com")

    with pytest.raises(RuntimeError, match="embedding service unavailable"):
        asyncio.run(
            ingest_document(
                session=pg_session,
                user_id=user.id,
                filename="notes.txt",
                content_type="text/plain",
                file_content=b"Python is a programming language.",
            )
        )

    documents = list(
        pg_session.exec(select(Document).where(Document.user_id == user.id)).all()
    )
    assert len(documents) == 1
    assert documents[0].status == "failed"
    assert documents[0].chunk_count == 0
    assert get_chunks(pg_session, documents[0].id) == []
