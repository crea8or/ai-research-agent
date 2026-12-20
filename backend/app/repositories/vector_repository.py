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
    document_id: str | None = None,
    min_similarity: float = 0.0,
) -> list[DocumentChunk]:

    _validate_embedding_dimensions(
        query_embedding,
        get_settings().embedding_dimensions,
    )

    if limit < 1 or limit > 50:
        raise ValueError("Limit must be between 1 and 50")

    if not 0.0 <= min_similarity <= 1.0:
        raise ValueError("Invalid similarity threshold")

    distance = DocumentChunk.embedding.cosine_distance(query_embedding)

    similarity = 1 - distance

    statement = (
        select(DocumentChunk, similarity.label("similarity"))
        .where(DocumentChunk.user_id == user_id)
        .order_by(distance)
        .limit(limit)
    )

    if document_id is not None:
        statement = statement.where(DocumentChunk.document_id == document_id)

    results = session.exec(statement).all()

    # Apply min_similarity filter in Python for reliable filtering
    filtered_results = [
        {
            "chunk": chunk,
            "similarity": float(score),
        }
        for chunk, score in results
        if score is not None and score >= min_similarity
    ]

    return filtered_results
