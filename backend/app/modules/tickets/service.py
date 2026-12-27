"""Ticket business rules. Used by both the REST API and the AI agent tools."""

from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.modules.conversations import service as conversation_service
from app.modules.equipment import service as equipment_service
from app.modules.tickets import repository
from app.modules.tickets.models import MaintenanceTicket, TicketStatus
from app.modules.tickets.schemas import TicketCreate, TicketUpdate
from app.modules.users.models import User, UserRole

MANAGER_ROLES = {UserRole.SUPERVISOR, UserRole.ADMIN}


def create_ticket(db: Session, user: User, data: TicketCreate) -> MaintenanceTicket:
    equipment = equipment_service.get_equipment(db, data.equipment_id)
    if data.conversation_id is not None:  # can only link your own conversations
        conversation_service.get_user_conversation(db, user, data.conversation_id)
    ticket = MaintenanceTicket(
        **data.model_dump(exclude={"location"}),
        location=data.location or equipment.location,
        created_by=user.id,
        ticket_number=f"TMP-{uuid4().hex[:12]}",  # replaced below once the id is known
    )
    repository.add(db, ticket)
    ticket.ticket_number = f"FF-{ticket.id:05d}"  # short and easy to say out loud
    db.commit()
    return get_ticket(db, ticket.id)


def get_ticket(db: Session, ticket_id: int) -> MaintenanceTicket:
    ticket = repository.get_by_id(db, ticket_id)
    if not ticket:
        raise NotFoundError("Ticket not found")
    return ticket


def get_ticket_by_number(db: Session, ticket_number: str) -> MaintenanceTicket:
    number = ticket_number.strip().upper().replace(" ", "")
    if number.isdigit():  # "42" or "00042" spoken without the prefix
        number = f"FF-{int(number):05d}"
    ticket = repository.get_by_number(db, number)
    if not ticket:
        raise NotFoundError(f"Ticket {number} was not found")
    return ticket


def ensure_can_update(user: User, ticket: MaintenanceTicket, data: TicketUpdate) -> None:
    """Technicians may edit their own tickets but not close them; managers may do anything."""
    if user.role in MANAGER_ROLES:
        return
    if ticket.created_by != user.id:
        raise PermissionDeniedError("You can only update tickets you created")
    if data.status == TicketStatus.CLOSED:
        raise PermissionDeniedError("Only a supervisor or admin can close a ticket")


def update_ticket(db: Session, user: User, ticket: MaintenanceTicket, data: TicketUpdate) -> MaintenanceTicket:
    ensure_can_update(user, ticket, data)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(ticket, field, value)
    db.commit()
    return get_ticket(db, ticket.id)
