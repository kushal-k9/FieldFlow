from fastapi import APIRouter, Depends, Query, status

from app.core.pagination import Page, Pagination, paginate
from app.db.session import DbSession
from app.modules.auth.dependencies import CurrentUser, require_roles
from app.modules.equipment import repository, service
from app.modules.equipment.models import EquipmentStatus
from app.modules.equipment.schemas import EquipmentCreate, EquipmentRead, EquipmentUpdate
from app.modules.users.models import UserRole

router = APIRouter(prefix="/equipment", tags=["Equipment"])

managers_only = [Depends(require_roles(UserRole.SUPERVISOR, UserRole.ADMIN))]


@router.post("", response_model=EquipmentRead, status_code=status.HTTP_201_CREATED, dependencies=managers_only)
def create_equipment(data: EquipmentCreate, db: DbSession):
    return service.create_equipment(db, data)


@router.get("", response_model=Page[EquipmentRead])
def list_equipment(
    db: DbSession,
    _: CurrentUser,
    pagination: Pagination,
    search: str | None = Query(None, max_length=100),
    status: EquipmentStatus | None = None,
    category: str | None = None,
):
    query = repository.list_query(search=search, status=status, category=category)
    return paginate(db, query, pagination)


@router.get("/{equipment_id}", response_model=EquipmentRead)
def get_equipment(equipment_id: int, db: DbSession, _: CurrentUser):
    return service.get_equipment(db, equipment_id)


@router.patch("/{equipment_id}", response_model=EquipmentRead, dependencies=managers_only)
def update_equipment(equipment_id: int, data: EquipmentUpdate, db: DbSession):
    return service.update_equipment(db, equipment_id, data)
