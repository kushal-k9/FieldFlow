from sqlalchemy import Select, or_, select
from sqlalchemy.orm import Session, joinedload

from app.modules.equipment.models import Equipment
from app.modules.tickets.models import MaintenanceTicket, TicketPriority, TicketStatus


def _base_query() -> Select:
    # Load equipment + creator in the same query (avoids one extra query per row).
    return select(MaintenanceTicket).options(
        joinedload(MaintenanceTicket.equipment), joinedload(MaintenanceTicket.creator)
    )


def get_by_id(db: Session, ticket_id: int) -> MaintenanceTicket | None:
    return db.scalar(_base_query().where(MaintenanceTicket.id == ticket_id))


def get_by_number(db: Session, ticket_number: str) -> MaintenanceTicket | None:
    return db.scalar(_base_query().where(MaintenanceTicket.ticket_number == ticket_number))


def list_query(
    *,
    search: str | None = None,
    status: TicketStatus | None = None,
    priority: TicketPriority | None = None,
    equipment_id: int | None = None,
) -> Select:
    query = _base_query().order_by(MaintenanceTicket.created_at.desc(), MaintenanceTicket.id.desc())
    if search:
        pattern = f"%{search}%"
        query = query.join(MaintenanceTicket.equipment).where(
            or_(
                MaintenanceTicket.ticket_number.ilike(pattern),
                MaintenanceTicket.title.ilike(pattern),
                MaintenanceTicket.description.ilike(pattern),
                Equipment.equipment_code.ilike(pattern),
            )
        )
    if status:
        query = query.where(MaintenanceTicket.status == status)
    if priority:
        query = query.where(MaintenanceTicket.priority == priority)
    if equipment_id:
        query = query.where(MaintenanceTicket.equipment_id == equipment_id)
    return query


def search_history(db: Session, equipment_id: int, text: str | None, limit: int = 10) -> list[MaintenanceTicket]:
    query = list_query(equipment_id=equipment_id).limit(limit)
    if text:
        pattern = f"%{text}%"
        query = query.where(
            or_(MaintenanceTicket.title.ilike(pattern), MaintenanceTicket.description.ilike(pattern))
        )
    return list(db.scalars(query).unique())


def add(db: Session, ticket: MaintenanceTicket) -> MaintenanceTicket:
    db.add(ticket)
    db.flush()
    return ticket
