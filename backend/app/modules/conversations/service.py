from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.modules.conversations import repository
from app.modules.conversations.models import Conversation, Message, MessageRole, MessageType
from app.modules.users.models import User

DEFAULT_TITLE = "New conversation"


def create_conversation(db: Session, user: User, title: str | None = None) -> Conversation:
    conversation = repository.add(db, Conversation(user_id=user.id, title=title or DEFAULT_TITLE))
    db.commit()
    db.refresh(conversation)
    return conversation


def get_user_conversation(db: Session, user: User, conversation_id: int) -> Conversation:
    """Return the conversation only if it belongs to `user` (404 otherwise, so ids can't be probed)."""
    conversation = repository.get_by_id(db, conversation_id)
    if not conversation or conversation.user_id != user.id:
        raise NotFoundError("Conversation not found")
    return conversation


def delete_conversation(db: Session, user: User, conversation_id: int) -> None:
    conversation = get_user_conversation(db, user, conversation_id)
    db.delete(conversation)
    db.commit()


def add_message(
    db: Session,
    conversation: Conversation,
    role: MessageRole,
    content: str,
    message_type: MessageType = MessageType.TEXT,
) -> Message:
    """Save a message (caller commits). The first user message becomes the conversation title."""
    if role == MessageRole.USER and conversation.title == DEFAULT_TITLE:
        conversation.title = _make_title(content)
    message = repository.add_message(
        db,
        Message(conversation_id=conversation.id, role=role, content=content, message_type=message_type),
    )
    conversation.updated_at = func.now()  # bump so recent conversations sort first
    return message


def _make_title(text: str, max_words: int = 7) -> str:
    words = text.strip().split()
    title = " ".join(words[:max_words])
    return (title + "…" if len(words) > max_words else title)[:200] or DEFAULT_TITLE
