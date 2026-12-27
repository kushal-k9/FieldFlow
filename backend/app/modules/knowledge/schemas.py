from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.tickets.schemas import EquipmentBrief


class KnowledgeCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    content: str = Field(min_length=10, max_length=20000)
    category: str = Field(min_length=2, max_length=50, examples=["troubleshooting"])
    equipment_id: int | None = None


class KnowledgeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    category: str
    equipment_id: int | None
    equipment: EquipmentBrief | None
    created_at: datetime
