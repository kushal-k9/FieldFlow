"""Import every module's models so SQLAlchemy and Alembic know about all tables.

Add a line here whenever a new module defines models.
"""

from app.db.base import Base
from app.modules.conversations.models import Conversation, Message
from app.modules.equipment.models import Equipment
from app.modules.knowledge.models import KnowledgeDocument
from app.modules.tickets.models import MaintenanceTicket
from app.modules.users.models import User

__all__ = [
    "Base",
    "Conversation",
    "Equipment",
    "KnowledgeDocument",
    "MaintenanceTicket",
    "Message",
    "User",
]
