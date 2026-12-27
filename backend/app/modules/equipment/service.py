from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.modules.equipment import repository
from app.modules.equipment.models import Equipment
from app.modules.equipment.schemas import EquipmentCreate, EquipmentUpdate, normalize_equipment_code


def create_equipment(db: Session, data: EquipmentCreate) -> Equipment:
    if repository.get_by_code(db, data.equipment_code):
        raise ConflictError(f"Equipment code {data.equipment_code} already exists")
    equipment = repository.add(db, Equipment(**data.model_dump()))
    db.commit()
    db.refresh(equipment)
    return equipment


def get_equipment(db: Session, equipment_id: int) -> Equipment:
    equipment = repository.get_by_id(db, equipment_id)
    if not equipment:
        raise NotFoundError("Equipment not found")
    return equipment


def get_equipment_by_code(db: Session, code: str) -> Equipment:
    normalized = normalize_equipment_code(code)
    equipment = repository.get_by_code(db, normalized)
    if not equipment:
        raise NotFoundError(f"No equipment with code {normalized} exists")
    return equipment


def update_equipment(db: Session, equipment_id: int, data: EquipmentUpdate) -> Equipment:
    equipment = get_equipment(db, equipment_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(equipment, field, value)
    db.commit()
    db.refresh(equipment)
    return equipment
