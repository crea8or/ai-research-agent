from datetime import UTC, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import JSON, Column, DateTime, Index, Text
from sqlmodel import Field, SQLModel


class DocumentChunk(SQLModel, table=True):
    __tablename__ = "document_chunks"
    __table_args__ = (
        Index(
            "ix_document_chunks_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )

    id: int | None = Field(
        default=None,
        primary_key=True,
    )

    user_id: int = Field(
        foreign_key="users.id",
        index=True,
    )

    document_id: str = Field(
        foreign_key="documents.id",
        index=True,
        max_length=36,
    )

    content: str = Field(
        sa_column=Column(Text, nullable=False),
    )

    embedding: list[float] = Field(
        sa_column=Column(Vector(768), nullable=False),
    )

    metadata_: dict = Field(
        default_factory=dict,
        sa_column=Column(
            "metadata",
            JSON,
            nullable=False,
        ),
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        sa_column=Column(
            DateTime(timezone=True),
            nullable=False,
        ),
    )
