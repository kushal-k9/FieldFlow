from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.tickets.models import IssueCategory, TicketPriority, TicketStatus


class TicketCreate(BaseModel):
    equipment_id: int
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=3, max_length=5000)
    priority: TicketPriority = TicketPriority.MEDIUM
    issue_category: IssueCategory = IssueCategory.OTHER
    location: str | None = Field(default=None, max_length=150)
    conversation_id: int | None = None
    ai_generated_summary: str | None = Field(default=None, max_length=5000)


class TicketUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, min_length=3, max_length=5000)
    priority: TicketPriority | None = None
    status: TicketStatus | None = None
    issue_category: IssueCategory | None = None
    location: str | None = Field(default=None, max_length=150)


class EquipmentBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    equipment_code: str
    name: str


class UserBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str


class TicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_number: str
    title: str
    description: str
    issue_category: IssueCategory
    priority: TicketPriority
    status: TicketStatus
    location: str | None
    ai_generated_summary: str | None
    conversation_id: int | None
    equipment: EquipmentBrief
    creator: UserBrief
    created_at: datetime
    updated_at: datetime
