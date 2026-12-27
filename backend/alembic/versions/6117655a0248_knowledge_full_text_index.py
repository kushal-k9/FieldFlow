"""knowledge full text index

Adds a GIN index so knowledge-base searches use PostgreSQL full-text search
instead of scanning every document. The expression must match
app/modules/knowledge/retriever.py::_DOCUMENT_VECTOR.

Revision ID: 6117655a0248
Revises: 792c00d7dc32
Create Date: 2026-12-22
"""

from collections.abc import Sequence

from alembic import op

revision: str = "6117655a0248"
down_revision: str | None = "792c00d7dc32"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        "CREATE INDEX ix_knowledge_documents_fts ON knowledge_documents "
        "USING gin (to_tsvector('english', title || ' ' || content))"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_knowledge_documents_fts")
