from pydantic import BaseModel, Field


class RAGRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=4000,
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=10,
    )

    document_id: str | None = None


class RAGSource(BaseModel):
    reference: str
    document_id: str
    page: int | None = None
    filename: str | None = None
    similarity: float
    content: str


class RAGResponse(BaseModel):
    answer: str
    sources: list[RAGSource]
