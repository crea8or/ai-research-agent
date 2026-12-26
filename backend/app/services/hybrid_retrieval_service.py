from sqlmodel import Session

from app.repositories.keyword_repository import (
    search_keyword_chunks,
)
from app.repositories.vector_repository import (
    search_similar_chunks,
)
from app.services.ranking_service import (
    reciprocal_rank_fusion,
)


def retrieve_hybrid_context(
    session: Session,
    user_id: int,
    query: str,
    query_embedding: list[float],
    candidate_limit: int = 20,
    top_k: int = 10,
    document_id: str | None = None,
) -> list[dict]:

    vector_results = search_similar_chunks(
        session=session,
        user_id=user_id,
        query_embedding=query_embedding,
        limit=candidate_limit,
        document_id=document_id,
    )

    keyword_results = search_keyword_chunks(
        session=session,
        user_id=user_id,
        query=query,
        limit=candidate_limit,
        document_id=document_id,
    )

    ranked_results = reciprocal_rank_fusion(
        [
            vector_results,
            keyword_results,
        ]
    )

    return ranked_results[:top_k]
