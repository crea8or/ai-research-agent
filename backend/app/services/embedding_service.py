import httpx

from app.config import get_settings

settings = get_settings()


async def generate_embeddings(
    texts: list[str],
    task: str = "document",
) -> list[list[float]]:

    if not texts:
        return []

    if task not in {"document", "query"}:
        raise ValueError("Invalid embedding task")

    prefix = "search_document:" if task == "document" else "search_query:"

    inputs = [f"{prefix} {text}" for text in texts]

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{settings.ollama_base_url}/api/embed",
            json={
                "model": settings.ollama_embedding_model,
                "input": inputs,
            },
        )

        response.raise_for_status()

    embeddings = response.json()["embeddings"]

    if len(embeddings) != len(texts):
        raise ValueError("Embedding count mismatch")

    for embedding in embeddings:
        if len(embedding) != settings.embedding_dimensions:
            raise ValueError("Unexpected embedding dimensions")

    return embeddings


async def generate_document_embedding(
    text: str,
) -> list[float]:

    results = await generate_embeddings(
        [text],
        task="document",
    )

    return results[0]


async def generate_query_embedding(
    text: str,
) -> list[float]:

    results = await generate_embeddings(
        [text],
        task="query",
    )

    return results[0]
