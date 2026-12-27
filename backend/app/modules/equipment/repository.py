from sqlalchemy import Select, or_, select
from sqlalchemy.orm import Session

from app.modules.equipment.models import Equipment, EquipmentStatus


def get_by_id(db: Session, equipment_id: int) -> Equipment | None:
    return db.get(Equipment, equipment_id)


def get_by_code(db: Session, code: str) -> Equipment | None:
    return db.scalar(select(Equipment).where(Equipment.equipment_code == code))


def list_query(
    *, search: str | None = None, status: EquipmentStatus | None = None, category: str | None = None
) -> Select:
    query = select(Equipment).order_by(Equipment.equipment_code)
    if search:
        pattern = f"%{search}%"
        query = query.where(
            or_(
                Equipment.equipment_code.ilike(pattern),
                Equipment.name.ilike(pattern),
                Equipment.location.ilike(pattern),
            )
        )
    if status:
        query = query.where(Equipment.status == status)
    if category:
        query = query.where(Equipment.category == category)
    return query


def add(db: Session, equipment: Equipment) -> Equipment:
    db.add(equipment)
    db.flush()
    return equipment
