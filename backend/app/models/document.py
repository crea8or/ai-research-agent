from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


class Document(SQLModel, table=True):
    __tablename__ = "documents"

    id: str = Field(primary_key=True, max_length=36)

    user_id: int = Field(
        foreign_key="users.id",
        index=True,
    )

    filename: str = Field(max_length=255)

    content_type: str = Field(max_length=100)

    file_size: int

    status: str = Field(
        default="processing",
        max_length=20,
    )

    chunk_count: int = Field(default=0)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
    )
