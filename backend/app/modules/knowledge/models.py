from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.modules.equipment.models import Equipment


class KnowledgeDocument(TimestampMixin, Base):
    __tablename__ = "knowledge_documents"
    # A GIN full-text index on (title || ' ' || content) is created in a migration
    # (expression indexes are PostgreSQL-specific, so they are kept out of the model).

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(50), index=True)
    equipment_id: Mapped[int | None] = mapped_column(
        ForeignKey("equipment.id", ondelete="SET NULL"), index=True
    )

    equipment: Mapped[Equipment | None] = relationship()
