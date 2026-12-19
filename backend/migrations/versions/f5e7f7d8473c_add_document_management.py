"""add document management

Revision ID: f5e7f7d8473c
Revises: c65c0c6ed487
Create Date: 2026-12-19 21:09:21.307910

"""
from typing import Sequence, Union

import sqlalchemy as sa
import sqlmodel
from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'f5e7f7d8473c'
down_revision: Union[str, Sequence[str], None] = 'c65c0c6ed487'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'documents',
        sa.Column('id', sqlmodel.sql.sqltypes.AutoString(length=36), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('filename', sqlmodel.sql.sqltypes.AutoString(length=255), nullable=False),
        sa.Column('content_type', sqlmodel.sql.sqltypes.AutoString(length=100), nullable=False),
        sa.Column('file_size', sa.Integer(), nullable=False),
        sa.Column('status', sqlmodel.sql.sqltypes.AutoString(length=20), nullable=False),
        sa.Column('chunk_count', sa.Integer(), nullable=False),
        sa.Column('created_at', sqlmodel.sql.sqltypes.UTCDateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_documents_user_id'), 'documents', ['user_id'], unique=False)
    with op.batch_alter_table('document_chunks') as batch_op:
        batch_op.alter_column(
            'document_id',
            existing_type=sa.VARCHAR(length=100),
            type_=sqlmodel.sql.sqltypes.AutoString(length=36),
            existing_nullable=False,
        )
        batch_op.create_foreign_key(
            'fk_document_chunks_document_id_documents',
            'documents',
            ['document_id'],
            ['id'],
        )


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('document_chunks') as batch_op:
        batch_op.drop_constraint(
            'fk_document_chunks_document_id_documents',
            type_='foreignkey',
        )
        batch_op.alter_column(
            'document_id',
            existing_type=sqlmodel.sql.sqltypes.AutoString(length=36),
            type_=sa.VARCHAR(length=100),
            existing_nullable=False,
        )
    op.drop_index(op.f('ix_documents_user_id'), table_name='documents')
    op.drop_table('documents')
