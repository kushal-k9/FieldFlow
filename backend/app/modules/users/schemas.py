from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr

from app.modules.users.models import UserRole


class UserRead(BaseModel):
    """Public representation of a user. Never includes the password hash."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    role: UserRole
    created_at: datetime
