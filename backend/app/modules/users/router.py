from fastapi import APIRouter, Depends, Query

from app.db.session import DbSession
from app.modules.auth.dependencies import require_roles
from app.modules.users import repository
from app.modules.users.models import UserRole
from app.modules.users.schemas import UserRead

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("", response_model=list[UserRead], dependencies=[Depends(require_roles(UserRole.ADMIN))])
def list_users(
    db: DbSession,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    """List all users (admins only)."""
    return repository.list_users(db, skip=skip, limit=limit)
