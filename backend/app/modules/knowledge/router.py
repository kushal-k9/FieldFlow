from fastapi import APIRouter, Depends, Query, status

from app.core.pagination import Page, Pagination, paginate
from app.db.session import DbSession
from app.modules.auth.dependencies import CurrentUser, require_roles
from app.modules.knowledge import service
from app.modules.knowledge.schemas import KnowledgeCreate, KnowledgeRead
from app.modules.users.models import UserRole

router = APIRouter(prefix="/knowledge", tags=["Knowledge base"])


@router.post(
    "",
    response_model=KnowledgeRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(UserRole.SUPERVISOR, UserRole.ADMIN))],
)
def create_document(data: KnowledgeCreate, db: DbSession):
    return service.create_document(db, data)


@router.get("", response_model=Page[KnowledgeRead])
def list_documents(db: DbSession, _: CurrentUser, pagination: Pagination, category: str | None = None):
    return paginate(db, service.list_query(category), pagination)


@router.get("/search", response_model=list[KnowledgeRead])
def search_documents(
    db: DbSession,
    _: CurrentUser,
    q: str = Query(min_length=2, max_length=200),
    equipment_code: str | None = None,
    limit: int = Query(5, ge=1, le=20),
):
    return service.search_documents(db, q, equipment_code, limit)


@router.get("/{document_id}", response_model=KnowledgeRead)
def get_document(document_id: int, db: DbSession, _: CurrentUser):
    return service.get_document(db, document_id)
