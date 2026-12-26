from sqlalchemy import func, select
from sqlmodel import Session

from app.models.document_chunk import DocumentChunk


def search_keyword_chunks(
    session: Session,
    user_id: int,
    query: str,
    limit: int = 20,
    document_id: str | None = None,
) -> list[dict]:

    search_query = func.plainto_tsquery(
        "english",
        query,
    )

    rank = func.ts_rank_cd(
        DocumentChunk.search_vector,
        search_query,
    )

    statement = (
        select(
            DocumentChunk,
            rank.label("keyword_score"),
        )
        .where(DocumentChunk.user_id == user_id)
        .where(DocumentChunk.search_vector.op("@@")(search_query))
        .order_by(rank.desc())
        .limit(limit)
    )

    if document_id is not None:
        statement = statement.where(DocumentChunk.document_id == document_id)

    results = session.exec(statement).all()

    return [
        {
            "chunk": chunk,
            "keyword_score": float(score),
        }
        for chunk, score in results
    ]
