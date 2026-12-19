import pytest
from sqlmodel import select

from app.models.document import Document
from app.services import document_ingestion_service
from app.services.document_ingestion_service import MAX_FILE_SIZE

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


@pytest.mark.integration
def test_upload_requires_authentication(client):
    response = client.post(
        "/documents/upload",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )

    assert response.status_code == 401


@pytest.mark.integration
def test_upload_rejects_unsupported_extension(client):
    token = register_and_login(client, "doc-ext@example.com")

    response = client.post(
        "/documents/upload",
        headers=auth_headers(token),
        files={"file": ("script.exe", b"hello", "application/octet-stream")},
    )

    assert response.status_code == 415


@pytest.mark.integration
def test_upload_rejects_oversized_file(client):
    token = register_and_login(client, "doc-size@example.com")

    response = client.post(
        "/documents/upload",
        headers=auth_headers(token),
        files={
            "file": (
                "large.txt",
                b"a" * (MAX_FILE_SIZE + 1),
                "text/plain",
            )
        },
    )

    assert response.status_code == 413


@pytest.mark.integration
def test_upload_rejects_empty_file(client):
    token = register_and_login(client, "doc-empty@example.com")

    response = client.post(
        "/documents/upload",
        headers=auth_headers(token),
        files={"file": ("empty.txt", b"", "text/plain")},
    )

    assert response.status_code == 422


@pytest.mark.integration
def test_upload_rejects_file_with_mismatched_content(client):
    token = register_and_login(client, "doc-content@example.com")

    fake_pdf = client.post(
        "/documents/upload",
        headers=auth_headers(token),
        files={"file": ("fake.pdf", b"not really a pdf", "application/pdf")},
    )
    invalid_txt = client.post(
        "/documents/upload",
        headers=auth_headers(token),
        files={"file": ("binary.txt", b"\xff\xfe\x00\x00", "text/plain")},
    )

    assert fake_pdf.status_code == 422
    assert "not a valid PDF" in fake_pdf.json()["detail"]
    assert invalid_txt.status_code == 422
    assert "UTF-8" in invalid_txt.json()["detail"]


@pytest.mark.integration
def test_upload_txt_creates_document_and_chunks(client, monkeypatch, db_session):
    embedding_calls = []
    stub_embeddings(monkeypatch, embedding_calls)
    token = register_and_login(client, "doc-owner@example.com")
    other_token = register_and_login(client, "doc-other@example.com")

    profile = client.get("/users/me", headers=auth_headers(token))
    assert profile.status_code == 200
    user_id = profile.json()["id"]

    response = client.post(
        "/documents/upload",
        headers=auth_headers(token),
        files={
            "file": (
                "notes.txt",
                b"Retrieval augmented generation combines search and generation.",
                "text/plain",
            )
        },
    )

    assert response.status_code == 201
    document = response.json()
    assert document["filename"] == "notes.txt"
    assert document["status"] == "completed"
    assert document["chunk_count"] == 1
    assert len(embedding_calls) == 1
    assert embedding_calls[0][1] == "document"

    stored_document = db_session.get(Document, document["id"])
    assert stored_document is not None
    assert stored_document.user_id == user_id

    owner_documents = client.get(
        "/documents",
        headers=auth_headers(token),
    )
    other_documents = client.get(
        "/documents",
        headers=auth_headers(other_token),
    )

    assert owner_documents.status_code == 200
    assert [item["id"] for item in owner_documents.json()] == [document["id"]]
    assert other_documents.status_code == 200
    assert other_documents.json() == []


@pytest.mark.integration
def test_upload_pdf_creates_document_and_chunks(
    client,
    monkeypatch,
    sample_pdf_bytes,
):
    embedding_calls = []
    stub_embeddings(monkeypatch, embedding_calls)
    token = register_and_login(client, "doc-pdf@example.com")

    response = client.post(
        "/documents/upload",
        headers=auth_headers(token),
        files={"file": ("sample.pdf", sample_pdf_bytes, "application/pdf")},
    )

    assert response.status_code == 201
    document = response.json()
    assert document["filename"] == "sample.pdf"
    assert document["status"] == "completed"
    assert document["chunk_count"] == 1
    assert len(embedding_calls) == 1
    assert embedding_calls[0][0] == ["Python is a programming language."]


@pytest.mark.integration
def test_upload_with_no_extractable_text_marks_document_failed(
    client,
    monkeypatch,
    db_session,
):
    embedding_calls = []
    stub_embeddings(monkeypatch, embedding_calls)
    token = register_and_login(client, "doc-no-text@example.com")

    profile = client.get("/users/me", headers=auth_headers(token))
    assert profile.status_code == 200
    user_id = profile.json()["id"]

    response = client.post(
        "/documents/upload",
        headers=auth_headers(token),
        files={"file": ("blank.txt", b"   \n\n\t  ", "text/plain")},
    )

    assert response.status_code == 422
    assert "No extractable text found in document" in response.json()["detail"]
    assert embedding_calls == []

    failed_document = db_session.exec(
        select(Document).where(Document.user_id == user_id)
    ).one()
    assert failed_document.filename == "blank.txt"
    assert failed_document.status == "failed"
    assert failed_document.chunk_count == 0
