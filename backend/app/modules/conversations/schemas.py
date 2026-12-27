from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.conversations.models import ConversationStatus, MessageRole, MessageType


class ConversationCreate(BaseModel):
    title: str | None = Field(default=None, max_length=200)


class ConversationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    status: ConversationStatus
    created_at: datetime
    updated_at: datetime


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    role: MessageRole
    content: str
    message_type: MessageType
    created_at: datetime


class ConversationDetail(ConversationRead):
    messages: list[MessageRead]
