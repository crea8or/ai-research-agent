from sqlmodel import Session

from app.services.llm_service import generate_response
from app.services.rag_prompt_service import build_rag_prompt
from app.services.retrieval_service import retrieve_context


async def generate_rag_response(
    session: Session,
    user_id: int,
    question: str,
    top_k: int = 5,
    document_id: str | None = None,
) -> dict:

    # Step 1: Retrieve relevant document chunks.
    chunks = await retrieve_context(
        session=session,
        user_id=user_id,
        query=question,
        top_k=top_k,
        document_id=document_id,
    )

    if not chunks:
        return {
            "answer": (
                "I couldn't find relevant information in your uploaded documents."
            ),
            "sources": [],
        }

    # Step 2: Construct augmented prompt.
    messages = build_rag_prompt(
        question=question,
        chunks=chunks,
    )

    # Step 3: Generate answer using existing LLM service.
    response = await generate_response(messages)

    # Step 4: Build source references.
    sources = [
        {
            "reference": f"R{index}",
            "document_id": chunk["document_id"],
            "page": chunk["metadata"].get("page"),
            "filename": chunk["metadata"].get("filename"),
            "similarity": chunk["similarity"],
            "content": chunk["content"],
        }
        for index, chunk in enumerate(chunks, start=1)
    ]

    return {
        "answer": response.content,
        "sources": sources,
    }
