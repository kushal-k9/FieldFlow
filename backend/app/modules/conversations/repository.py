from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.modules.conversations.models import Conversation, Message, MessageRole, MessageType


def get_by_id(db: Session, conversation_id: int) -> Conversation | None:
    return db.get(Conversation, conversation_id)


def list_for_user_query(user_id: int) -> Select:
    return (
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
    )


def list_messages(db: Session, conversation_id: int) -> list[Message]:
    return list(
        db.scalars(select(Message).where(Message.conversation_id == conversation_id).order_by(Message.id))
    )


def recent_messages(
    db: Session, conversation_id: int, *, roles: tuple[MessageRole, ...], limit: int
) -> list[Message]:
    """Last `limit` messages with the given roles, oldest first."""
    rows = db.scalars(
        select(Message)
        .where(Message.conversation_id == conversation_id, Message.role.in_(roles))
        .order_by(Message.id.desc())
        .limit(limit)
    )
    return list(reversed(list(rows)))


def recent_tool_calls(db: Session, conversation_id: int, limit: int = 5) -> list[Message]:
    """Latest tool-call records (newest first). Used to find actions awaiting confirmation."""
    return list(
        db.scalars(
            select(Message)
            .where(
                Message.conversation_id == conversation_id,
                Message.message_type == MessageType.TOOL_CALL,
            )
            .order_by(Message.id.desc())
            .limit(limit)
        )
    )


def add_message(db: Session, message: Message) -> Message:
    db.add(message)
    db.flush()
    return message


def add(db: Session, conversation: Conversation) -> Conversation:
    db.add(conversation)
    db.flush()
    return conversation
