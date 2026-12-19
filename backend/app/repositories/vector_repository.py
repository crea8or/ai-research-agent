from sqlmodel import Session, select

from app.config import get_settings
from app.models.document_chunk import DocumentChunk


def _validate_embedding_dimensions(
    embedding: list[float],
    expected_dimensions: int,
) -> None:
    if len(embedding) != expected_dimensions:
        raise ValueError(
            "Invalid embedding dimensions: "
            f"expected {expected_dimensions}, got {len(embedding)}"
        )


def create_chunks(
    session: Session,
    user_id: int,
    document_id: str,
    chunks: list[str],
    embeddings: list[list[float]],
    metadata: list[dict] | None = None,
) -> list[DocumentChunk]:

    if len(chunks) != len(embeddings):
        raise ValueError("Chunk and embedding count mismatch")

    if metadata is None:
        metadata = [{} for _ in chunks]

    if len(chunks) != len(metadata):
        raise ValueError("Chunk and metadata count mismatch")

    if not chunks:
        return []

    expected_dimensions = get_settings().embedding_dimensions
    for embedding in embeddings:
        _validate_embedding_dimensions(embedding, expected_dimensions)

    records = [
        DocumentChunk(
            user_id=user_id,
            document_id=document_id,
            content=content,
            embedding=embedding,
            metadata_=chunk_metadata,
        )
        for content, embedding, chunk_metadata in zip(
            chunks,
            embeddings,
            metadata,
            strict=True,
        )
    ]

    session.add_all(records)
    session.flush()

    return records


def search_similar_chunks(
    session: Session,
    user_id: int,
    query_embedding: list[float],
    limit: int = 5,
) -> list[DocumentChunk]:

    _validate_embedding_dimensions(
        query_embedding,
        get_settings().embedding_dimensions,
    )

    distance = DocumentChunk.embedding.cosine_distance(query_embedding)

    statement = (
        select(DocumentChunk)
        .where(DocumentChunk.user_id == user_id)
        .order_by(distance)
        .limit(limit)
    )

    return list(session.exec(statement).all())
