from pydantic import BaseModel, Field


class RetrievalRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)

    top_k: int = Field(default=5, ge=1, le=50)

    document_id: str | None = None

    min_similarity: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
    )


class RetrievedChunk(BaseModel):
    content: str
    document_id: str
    metadata: dict
    similarity: float


class RetrievalResponse(BaseModel):
    query: str
    results: list[RetrievedChunk]
