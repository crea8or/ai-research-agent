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

    assert [result["chunk"].content for result in results] == ["The owner's document."]
    assert all(result["chunk"].user_id == owner.id for result in results)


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

    # Note: default min_similarity=0.0 filters out chunks with negative similarity
    # "opposite" (similarity=-1.0) is excluded; we expect 3 results
    ordered_results = search_similar_chunks(
        session=pg_session,
        user_id=user.id,
        query_embedding=make_embedding(1.0),
        limit=5,
    )

    assert [result["chunk"].content for result in ordered_results] == [
        "exact match",
        "diagonal",
        "orthogonal",
    ]

    limited_results = search_similar_chunks(
        session=pg_session,
        user_id=user.id,
        query_embedding=make_embedding(1.0),
        limit=2,
    )

    assert [result["chunk"].content for result in limited_results] == [
        "exact match",
        "diagonal",
    ]


@pytest.mark.integration
def test_search_applies_minimum_similarity_filter(pg_session):
    """Verify that min_similarity filters out chunks below the threshold."""
    user = make_user(pg_session, "similarity-filter@example.com")
    make_document(pg_session, user.id, "doc-filter")

    create_chunks(
        session=pg_session,
        user_id=user.id,
        document_id="doc-filter",
        chunks=[
            "high similarity chunk",
            "medium similarity chunk",
            "low similarity chunk",
        ],
        embeddings=[
            make_embedding(1.0),  # very similar → cos_sim=1.0 to query [1.0,0,...]
            make_embedding(
                1.0, 1.5
            ),  # medium similarity → cos_sim≈0.555 to query [1.0,0,...]
            make_embedding(0.0, 1.0),  # low similarity → cos_sim=0.0 (orthogonal)
        ],
    )
    pg_session.commit()

    # With min_similarity=0.7, only the highest similarity chunk should remain
    results = search_similar_chunks(
        session=pg_session,
        user_id=user.id,
        query_embedding=make_embedding(1.0),
        limit=5,
        min_similarity=0.7,
    )

    assert len(results) == 1
    assert results[0]["chunk"].content == "high similarity chunk"


@pytest.mark.integration
def test_search_filters_by_document_id(pg_session):
    """Verify that document_id filter restricts results to a specific document."""
    owner = make_user(pg_session, "doc-filter-owner@example.com")
    other_user = make_user(pg_session, "doc-filter-other@example.com")
    make_document(pg_session, owner.id, "doc-owner")
    make_document(pg_session, other_user.id, "doc-other")

    create_chunks(
        session=pg_session,
        user_id=owner.id,
        document_id="doc-owner",
        chunks=["Owner's chunk"],
        embeddings=[make_embedding(1.0)],
    )
    create_chunks(
        session=pg_session,
        user_id=other_user.id,
        document_id="doc-other",
        chunks=["Other user's chunk"],
        embeddings=[make_embedding(1.0)],
    )
    pg_session.commit()

    # Search with document_id filter should only return owner's chunks
    results = search_similar_chunks(
        session=pg_session,
        user_id=owner.id,
        query_embedding=make_embedding(1.0),
        limit=5,
        document_id="doc-owner",
    )

    assert len(results) == 1
    assert results[0]["chunk"].content == "Owner's chunk"

    # Without document_id filter, should still be isolated by user
    results_all = search_similar_chunks(
        session=pg_session,
        user_id=owner.id,
        query_embedding=make_embedding(1.0),
        limit=5,
    )
    assert len(results_all) == 1
    assert results_all[0]["chunk"].content == "Owner's chunk"


@pytest.mark.integration
def test_search_user_isolation_with_different_users_and_chunks(pg_session):
    """Critical multi-tenant security: users cannot retrieve another user's chunks.

    Tests that each user can only access their own document chunks even when
    multiple users have documents with similar content.
    """
    user_a = make_user(pg_session, "multi-tenant-a@example.com")
    user_b = make_user(pg_session, "multi-tenant-b@example.com")
    make_document(pg_session, user_a.id, "doc-a")
    make_document(pg_session, user_b.id, "doc-b")

    # User A's chunks
    create_chunks(
        session=pg_session,
        user_id=user_a.id,
        document_id="doc-a",
        chunks=["User A secret document"],
        embeddings=[make_embedding(1.0)],
    )

    # User B's chunks - different content
    create_chunks(
        session=pg_session,
        user_id=user_b.id,
        document_id="doc-b",
        chunks=["User B secret document"],
        embeddings=[make_embedding(1.0)],
    )
    pg_session.commit()

    # User A searching should only find their own chunks
    results_a = search_similar_chunks(
        session=pg_session,
        user_id=user_a.id,
        query_embedding=make_embedding(1.0),
        limit=5,
    )
    assert len(results_a) == 1
    assert results_a[0]["chunk"].content == "User A secret document"
    assert results_a[0]["chunk"].user_id == user_a.id

    # User B searching should only find their own chunks
    results_b = search_similar_chunks(
        session=pg_session,
        user_id=user_b.id,
        query_embedding=make_embedding(1.0),
        limit=5,
    )
    assert len(results_b) == 1
    assert results_b[0]["chunk"].content == "User B secret document"
    assert results_b[0]["chunk"].user_id == user_b.id

    # User A should NOT see User B's chunks even with a matching query
    results_a_cross = search_similar_chunks(
        session=pg_session,
        user_id=user_a.id,
        query_embedding=make_embedding(1.0),
        limit=5,
    )
    assert len(results_a_cross) == 1  # Only User A's chunk
    assert results_a_cross[0]["chunk"].user_id == user_a.id

    # User B should NOT see User A's chunks even with a matching query
    results_b_cross = search_similar_chunks(
        session=pg_session,
        user_id=user_b.id,
        query_embedding=make_embedding(1.0),
        limit=5,
    )
    assert len(results_b_cross) == 1  # Only User B's chunk
    assert results_b_cross[0]["chunk"].user_id == user_b.id
