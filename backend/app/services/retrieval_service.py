from sqlmodel import Session

from app.repositories.vector_repository import (
    search_similar_chunks,
)
from app.services.embedding_service import (
    generate_query_embedding,
)


async def retrieve_context(
    session: Session,
    user_id: int,
    query: str,
    top_k: int = 5,
    document_id: str | None = None,
    min_similarity: float = 0.0,
) -> list[dict]:

    if not query.strip():
        raise ValueError("Query cannot be empty")

    query_embedding = await generate_query_embedding(query)

    results = search_similar_chunks(
        session=session,
        user_id=user_id,
        query_embedding=query_embedding,
        limit=top_k,
        document_id=document_id,
        min_similarity=min_similarity,
    )

    return [
        {
            "content": result["chunk"].content,
            "document_id": result["chunk"].document_id,
            "metadata": result["chunk"].metadata_,
            "similarity": result["similarity"],
        }
        for result in results
    ]
