import pytest
from sqlmodel import select

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.user import User
from app.repositories.vector_repository import (
    create_chunks,
    search_similar_chunks,
)


def make_embedding(*values: float) -> list[float]:
    return list(values) + [0.0] * (768 - len(values))


def make_user(session, email: str) -> User:
    user = User(
        email=email,
        hashed_password="pytest-only-hashed-password",
    )
    session.add(user)
    session.commit()
    session.refresh(user)

    return user


def make_document(session, user_id: int, document_id: str) -> Document:
    document = Document(
        id=document_id,
        user_id=user_id,
        filename=f"{document_id}.txt",
        content_type="text/plain",
        file_size=10,
        status="completed",
    )
    session.add(document)
    session.commit()

    return document


def get_chunks(session, user_id: int) -> list[DocumentChunk]:
    statement = select(DocumentChunk).where(DocumentChunk.user_id == user_id)
    return list(session.exec(statement).all())


@pytest.mark.integration
def test_create_chunks_empty_lists(pg_session):
    user = make_user(pg_session, "empty-chunks@example.com")

    records = create_chunks(
        session=pg_session,
        user_id=user.id,
        document_id="doc-empty",
        chunks=[],
        embeddings=[],
    )

    assert records == []
    assert get_chunks(pg_session, user.id) == []


@pytest.mark.integration
@pytest.mark.parametrize(
    ("chunks", "embeddings"),
    [
        (["only a chunk"], []),
        ([], [make_embedding(1.0)]),
        (["first", "second"], [make_embedding(1.0)]),
    ],
)
def test_create_chunks_rejects_mismatched_counts(pg_session, chunks, embeddings):
    user = make_user(pg_session, "mismatched-counts@example.com")

    with pytest.raises(ValueError, match="Chunk and embedding count mismatch"):
        create_chunks(
            session=pg_session,
            user_id=user.id,
            document_id="doc-mismatch",
            chunks=chunks,
            embeddings=embeddings,
        )

    pg_session.rollback()
    assert get_chunks(pg_session, user.id) == []


@pytest.mark.integration
@pytest.mark.parametrize("bad_dimensions", [767, 769])
def test_create_chunks_rejects_invalid_embedding_dimensions(
    pg_session,
    bad_dimensions,
):
    user = make_user(pg_session, f"invalid-doc-dims-{bad_dimensions}@example.com")

    with pytest.raises(ValueError, match="Invalid embedding dimensions"):
        create_chunks(
            session=pg_session,
            user_id=user.id,
            document_id="doc-invalid-dims",
            chunks=["valid chunk", "invalid chunk"],
            embeddings=[
                make_embedding(1.0),
                [0.1] * bad_dimensions,
            ],
        )

    pg_session.rollback()
    assert get_chunks(pg_session, user.id) == []


@pytest.mark.integration
@pytest.mark.parametrize("bad_dimensions", [767, 769])
def test_search_rejects_invalid_query_dimensions(pg_session, bad_dimensions):
    user = make_user(pg_session, f"invalid-query-dims-{bad_dimensions}@example.com")
    make_document(pg_session, user.id, "doc-001")
    create_chunks(
        session=pg_session,
        user_id=user.id,
        document_id="doc-001",
        chunks=["Python is a programming language."],
        embeddings=[make_embedding(1.0)],
    )
    pg_session.commit()

    with pytest.raises(ValueError, match="Invalid embedding dimensions"):
        search_similar_chunks(
            session=pg_session,
            user_id=user.id,
            query_embedding=[0.1] * bad_dimensions,
            limit=1,
        )


@pytest.mark.integration
def test_search_is_isolated_by_user(pg_session):
    owner = make_user(pg_session, "vector-owner@example.com")
    other_user = make_user(pg_session, "vector-other@example.com")
    make_document(pg_session, owner.id, "doc-owner")
    make_document(pg_session, other_user.id, "doc-other")

    create_chunks(
        session=pg_session,
        user_id=owner.id,
        document_id="doc-owner",
        chunks=["The owner's document."],
        embeddings=[make_embedding(0.0, 1.0)],
    )
    create_chunks(
        session=pg_session,
        user_id=other_user.id,
        document_id="doc-other",
        chunks=["The other user's exact match."],
        embeddings=[make_embedding(1.0)],
    )
    pg_session.commit()

    results = search_similar_chunks(
        session=pg_session,
        user_id=owner.id,
        query_embedding=make_embedding(1.0),
        limit=5,
    )

    assert [result.content for result in results] == ["The owner's document."]
    assert all(result.user_id == owner.id for result in results)


@pytest.mark.integration
def test_search_returns_no_results_for_user_without_documents(pg_session):
    user_with_documents = make_user(pg_session, "has-documents@example.com")
    user_without_documents = make_user(pg_session, "no-documents@example.com")
    make_document(pg_session, user_with_documents.id, "doc-001")

    create_chunks(
        session=pg_session,
        user_id=user_with_documents.id,
        document_id="doc-001",
        chunks=["Python is a programming language."],
        embeddings=[make_embedding(1.0)],
    )
    pg_session.commit()

    results = search_similar_chunks(
        session=pg_session,
        user_id=user_without_documents.id,
        query_embedding=make_embedding(1.0),
        limit=5,
    )

    assert results == []


@pytest.mark.integration
def test_search_orders_by_similarity_and_applies_limit(pg_session):
    user = make_user(pg_session, "similarity-order@example.com")
    make_document(pg_session, user.id, "doc-order")

    create_chunks(
        session=pg_session,
        user_id=user.id,
        document_id="doc-order",
        chunks=[
            "orthogonal",
            "opposite",
            "exact match",
            "diagonal",
        ],
        embeddings=[
            make_embedding(0.0, 1.0),
            make_embedding(-1.0),
            make_embedding(1.0),
            make_embedding(1.0, 1.0),
        ],
    )
    pg_session.commit()

    ordered_results = search_similar_chunks(
        session=pg_session,
        user_id=user.id,
        query_embedding=make_embedding(1.0),
        limit=5,
    )

    assert [result.content for result in ordered_results] == [
        "exact match",
        "diagonal",
        "orthogonal",
        "opposite",
    ]

    limited_results = search_similar_chunks(
        session=pg_session,
        user_id=user.id,
        query_embedding=make_embedding(1.0),
        limit=2,
    )

    assert [result.content for result in limited_results] == [
        "exact match",
        "diagonal",
    ]
