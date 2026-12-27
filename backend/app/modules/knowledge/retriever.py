"""Document retrieval for the knowledge base.

`KeywordRetriever` uses PostgreSQL full-text search (with a LIKE fallback for SQLite tests).
To move to semantic search later, write an `EmbeddingRetriever` (pgvector) with the same
`search()` signature and return it from `get_retriever()`. Nothing else needs to change.
"""

import re
from typing import Protocol

from sqlalchemy import Select, func, literal_column, or_, select
from sqlalchemy.orm import Session, joinedload

from app.modules.knowledge.models import KnowledgeDocument


class Retriever(Protocol):
    def search(
        self, db: Session, query: str, *, equipment_id: int | None = None, limit: int = 5
    ) -> list[KnowledgeDocument]: ...


# Must match the expression of the GIN index created in the migration.
_DOCUMENT_VECTOR = func.to_tsvector(
    literal_column("'english'"),
    KnowledgeDocument.title + literal_column("' '") + KnowledgeDocument.content,
)


def _keywords(query: str) -> list[str]:
    # Only letters/digits survive, so user text can never inject tsquery syntax.
    return [word.lower() for word in re.findall(r"\w+", query) if len(word) > 2][:12]


class KeywordRetriever:
    def search(
        self, db: Session, query: str, *, equipment_id: int | None = None, limit: int = 5
    ) -> list[KnowledgeDocument]:
        words = _keywords(query)
        if not words:
            return []

        stmt: Select = select(KnowledgeDocument).options(joinedload(KnowledgeDocument.equipment))
        if equipment_id is not None:
            # Equipment-specific guides plus general guides that apply to everything.
            stmt = stmt.where(
                or_(KnowledgeDocument.equipment_id == equipment_id, KnowledgeDocument.equipment_id.is_(None))
            )

        if db.get_bind().dialect.name == "postgresql":
            ts_query = func.to_tsquery(literal_column("'english'"), " | ".join(words))  # match ANY word
            rank = func.ts_rank(_DOCUMENT_VECTOR, ts_query)
            stmt = stmt.where(_DOCUMENT_VECTOR.op("@@")(ts_query)).order_by(rank.desc())
        else:
            conditions = [KnowledgeDocument.title.ilike(f"%{w}%") for w in words]
            conditions += [KnowledgeDocument.content.ilike(f"%{w}%") for w in words]
            stmt = stmt.where(or_(*conditions)).order_by(KnowledgeDocument.id)

        return list(db.scalars(stmt.limit(limit)))


def get_retriever() -> Retriever:
    return KeywordRetriever()
