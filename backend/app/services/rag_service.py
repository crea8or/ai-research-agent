from sqlmodel import Session

from app.services.embedding_service import generate_query_embedding
from app.services.hybrid_retrieval_service import retrieve_hybrid_context
from app.services.llm_service import generate_response
from app.services.rag_prompt_service import build_rag_prompt
from app.services.reranking_service import RerankingService
from app.services.retrieval_service import retrieve_context

reranking_service = RerankingService()


async def generate_rag_response(
    session: Session,
    user_id: int,
    question: str,
    top_k: int = 5,
    document_id: str | None = None,
) -> dict:

    # Step 1: Generate query embedding for hybrid retrieval.
    query_embedding = await generate_query_embedding(question)

    # Step 2: Try hybrid retrieval (vector + keyword fusion) first.
    hybrid_results = retrieve_hybrid_context(
        session=session,
        user_id=user_id,
        query=question,
        query_embedding=query_embedding,
        candidate_limit=20,
        top_k=10,
        document_id=document_id,
    )

    # Step 2: Rerank hybrid results using the CrossEncoder reranker.
    if hybrid_results:
        final_results = reranking_service.rerank(
            query=question,
            candidates=hybrid_results,
            top_k=top_k,
        )
    else:
        # Fall back to vector-only retrieval as baseline comparison.
        fallback_chunks = await retrieve_context(
            session=session,
            user_id=user_id,
            query=question,
            top_k=top_k,
            document_id=document_id,
        )
        final_results = [
            {
                "chunk": fallback_chunk,
                "similarity": fallback_chunk["similarity"],
            }
            for fallback_chunk in fallback_chunks
        ]

    # Step 3: Normalize chunks to dict format expected by build_rag_prompt.
    # The "chunk" may be a DocumentChunk ORM object (from hybrid/keyword retrieval)
    # or a dict (from vector-only retrieve_context). Normalize to dict.
    normalized_chunks = []
    for final_result in final_results:
        chunk = final_result["chunk"]
        if isinstance(chunk, dict):
            normalized = {
                "document_id": chunk["document_id"],
                "metadata": chunk.get("metadata", {}),
                "content": chunk["content"],
            }
        else:
            # DocumentChunk ORM object
            normalized = {
                "document_id": chunk.document_id,
                "metadata": chunk.metadata_,
                "content": chunk.content,
            }
        normalized_chunks.append(normalized)

    messages = build_rag_prompt(
        question=question,
        chunks=normalized_chunks,
    )

    # Step 4: Generate answer using existing LLM service.
    response = await generate_response(messages)

    # Step 5: Build source references from final results.
    # Preserve document ID, page number, filename and chunk content so citations work.
    sources = []
    for index, final_result in enumerate(final_results):
        chunk = final_result["chunk"]
        if isinstance(chunk, dict):
            doc_id = chunk["document_id"]
            metadata = chunk.get("metadata", {})
        else:
            # DocumentChunk ORM object
            doc_id = chunk.document_id
            metadata = chunk.metadata_
        sources.append(
            {
                "reference": f"R{index + 1}",
                "document_id": doc_id,
                "page": metadata.get("page"),
                "filename": metadata.get("filename"),
                "similarity": final_result["similarity"],
                "content": chunk.content
                if hasattr(chunk, "content")
                else chunk["content"],
            }
        )

    return {
        "answer": response.content,
        "sources": sources,
    }
