from fastapi import APIRouter, Response, status

from app.core.pagination import Page, Pagination, paginate
from app.db.session import DbSession
from app.modules.auth.dependencies import CurrentUser
from app.modules.conversations import repository, service
from app.modules.conversations.schemas import (
    ConversationCreate,
    ConversationDetail,
    ConversationRead,
    MessageRead,
)

router = APIRouter(prefix="/conversations", tags=["Conversations"])


@router.post("", response_model=ConversationRead, status_code=status.HTTP_201_CREATED)
def create_conversation(data: ConversationCreate, db: DbSession, user: CurrentUser):
    return service.create_conversation(db, user, data.title)


@router.get("", response_model=Page[ConversationRead])
def list_conversations(db: DbSession, user: CurrentUser, pagination: Pagination):
    return paginate(db, repository.list_for_user_query(user.id), pagination)


@router.get("/{conversation_id}", response_model=ConversationDetail)
def get_conversation(conversation_id: int, db: DbSession, user: CurrentUser):
    return service.get_user_conversation(db, user, conversation_id)


@router.get("/{conversation_id}/messages", response_model=list[MessageRead])
def list_messages(conversation_id: int, db: DbSession, user: CurrentUser):
    service.get_user_conversation(db, user, conversation_id)
    return repository.list_messages(db, conversation_id)


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(conversation_id: int, db: DbSession, user: CurrentUser):
    service.delete_conversation(db, user, conversation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
