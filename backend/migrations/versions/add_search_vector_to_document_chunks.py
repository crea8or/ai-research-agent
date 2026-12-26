"""add search_vector to document_chunks

Revision ID: add_search_vector_to_document_chunks
Revises: f5e7f7d8473c
Create Date: 2026-12-26 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "add_search_vector_to_document_chunks"
down_revision: Union[str, Sequence[str], None] = "f5e7f7d8473c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # PostgreSQL-specific: add generated tsvector column and GIN index
    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            """
            ALTER TABLE document_chunks
            ADD COLUMN search_vector tsvector
            GENERATED ALWAYS AS (
                to_tsvector(
                    'english',
                    coalesce(content, '')
                )
            ) STORED;
            """
        )
        op.execute(
            """
            CREATE INDEX ix_document_chunks_search_vector
            ON document_chunks
            USING GIN (search_vector);
            """
        )


def downgrade() -> None:
    """Downgrade schema."""
    # PostgreSQL-specific: drop GIN index and generated column
    if op.get_bind().dialect.name == "postgresql":
        op.drop_index(
            "ix_document_chunks_search_vector",
            table_name="document_chunks",
        )
        op.execute(
            """
            ALTER TABLE document_chunks
            DROP COLUMN search_vector;
            """
        )
