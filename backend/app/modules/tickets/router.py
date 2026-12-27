from fastapi import APIRouter, Query, status

from app.core.pagination import Page, Pagination, paginate
from app.db.session import DbSession
from app.modules.auth.dependencies import CurrentUser
from app.modules.tickets import repository, service
from app.modules.tickets.models import TicketPriority, TicketStatus
from app.modules.tickets.schemas import TicketCreate, TicketRead, TicketUpdate

router = APIRouter(prefix="/tickets", tags=["Maintenance tickets"])


@router.post("", response_model=TicketRead, status_code=status.HTTP_201_CREATED)
def create_ticket(data: TicketCreate, db: DbSession, user: CurrentUser):
    return service.create_ticket(db, user, data)


@router.get("", response_model=Page[TicketRead])
def list_tickets(
    db: DbSession,
    _: CurrentUser,
    pagination: Pagination,
    search: str | None = Query(None, max_length=100),
    status: TicketStatus | None = None,
    priority: TicketPriority | None = None,
    equipment_id: int | None = None,
):
    query = repository.list_query(search=search, status=status, priority=priority, equipment_id=equipment_id)
    return paginate(db, query, pagination)


# Declared before "/{ticket_id}" so "number" isn't parsed as an id.
@router.get("/number/{ticket_number}", response_model=TicketRead)
def get_ticket_by_number(ticket_number: str, db: DbSession, _: CurrentUser):
    return service.get_ticket_by_number(db, ticket_number)


@router.get("/{ticket_id}", response_model=TicketRead)
def get_ticket(ticket_id: int, db: DbSession, _: CurrentUser):
    return service.get_ticket(db, ticket_id)


@router.patch("/{ticket_id}", response_model=TicketRead)
def update_ticket(ticket_id: int, data: TicketUpdate, db: DbSession, user: CurrentUser):
    ticket = service.get_ticket(db, ticket_id)
    return service.update_ticket(db, user, ticket, data)
