from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.equipment.models import EquipmentStatus


class EquipmentBase(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    location: str = Field(min_length=2, max_length=150)
    category: str = Field(min_length=2, max_length=50)
    status: EquipmentStatus = EquipmentStatus.OPERATIONAL


class EquipmentCreate(EquipmentBase):
    equipment_code: str = Field(min_length=2, max_length=50, examples=["PUMP-301"])

    @field_validator("equipment_code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return normalize_equipment_code(value)


class EquipmentUpdate(BaseModel):
    """All fields optional: only the ones sent are changed (PATCH semantics)."""

    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    location: str | None = Field(default=None, min_length=2, max_length=150)
    category: str | None = Field(default=None, min_length=2, max_length=50)
    status: EquipmentStatus | None = None


class EquipmentRead(EquipmentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    equipment_code: str
    created_at: datetime


def normalize_equipment_code(value: str) -> str:
    """'pump 301' / 'Pump-301' -> 'PUMP-301' so spoken codes match stored ones."""
    return "-".join(value.strip().upper().replace("_", " ").replace("-", " ").split())
