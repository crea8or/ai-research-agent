from sqlmodel import Session

from app.repositories import vector_repository
from app.services.embedding_service import generate_query_embedding


async def search_documents(
    session: Session,
    user_id: int,
    query: str,
    limit: int = 5,
):

    query_embedding = await generate_query_embedding(query)

    return vector_repository.search_similar_chunks(
        session=session,
        user_id=user_id,
        query_embedding=query_embedding,
        limit=limit,
    )
