from sqlalchemy import Select, select
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import NotFoundError
from app.modules.equipment import service as equipment_service
from app.modules.knowledge.models import KnowledgeDocument
from app.modules.knowledge.retriever import get_retriever
from app.modules.knowledge.schemas import KnowledgeCreate


def create_document(db: Session, data: KnowledgeCreate) -> KnowledgeDocument:
    if data.equipment_id is not None:
        equipment_service.get_equipment(db, data.equipment_id)  # 404 if it doesn't exist
    document = KnowledgeDocument(**data.model_dump())
    db.add(document)
    db.commit()
    return get_document(db, document.id)


def get_document(db: Session, document_id: int) -> KnowledgeDocument:
    document = db.scalar(
        select(KnowledgeDocument)
        .options(joinedload(KnowledgeDocument.equipment))
        .where(KnowledgeDocument.id == document_id)
    )
    if not document:
        raise NotFoundError("Document not found")
    return document


def list_query(category: str | None = None) -> Select:
    query = (
        select(KnowledgeDocument)
        .options(joinedload(KnowledgeDocument.equipment))
        .order_by(KnowledgeDocument.created_at.desc(), KnowledgeDocument.id.desc())
    )
    if category:
        query = query.where(KnowledgeDocument.category == category)
    return query


def search_documents(
    db: Session, query: str, equipment_code: str | None = None, limit: int = 5
) -> list[KnowledgeDocument]:
    equipment_id = None
    if equipment_code:
        equipment_id = equipment_service.get_equipment_by_code(db, equipment_code).id
    return get_retriever().search(db, query, equipment_id=equipment_id, limit=limit)
