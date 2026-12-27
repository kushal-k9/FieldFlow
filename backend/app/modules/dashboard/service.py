"""Read-only aggregates for the dashboard."""

from collections import Counter
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.equipment.models import Equipment, EquipmentStatus
from app.modules.tickets.models import MaintenanceTicket, TicketPriority, TicketStatus

OPEN_STATUSES = (TicketStatus.OPEN, TicketStatus.IN_PROGRESS, TicketStatus.ON_HOLD)
DONE_STATUSES = (TicketStatus.RESOLVED, TicketStatus.CLOSED)


def _count(db: Session, *conditions) -> int:
    return db.scalar(select(func.count(MaintenanceTicket.id)).where(*conditions)) or 0


def _as_utc(value: datetime) -> datetime:
    # SQLite returns naive datetimes; PostgreSQL returns aware ones.
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def get_stats(db: Session) -> dict:
    by_status = dict(db.execute(select(MaintenanceTicket.status, func.count()).group_by(MaintenanceTicket.status)).all())
    by_priority = dict(
        db.execute(select(MaintenanceTicket.priority, func.count()).group_by(MaintenanceTicket.priority)).all()
    )
    week_ago = datetime.now(UTC) - timedelta(days=7)

    return {
        "total_equipment": db.scalar(select(func.count(Equipment.id))) or 0,
        "equipment_needing_attention": db.scalar(
            select(func.count(Equipment.id)).where(Equipment.status != EquipmentStatus.OPERATIONAL)
        )
        or 0,
        "total_tickets": sum(by_status.values()),
        "open_tickets": _count(db, MaintenanceTicket.status.in_(OPEN_STATUSES)),
        "high_priority_open": _count(
            db,
            MaintenanceTicket.status.in_(OPEN_STATUSES),
            MaintenanceTicket.priority.in_((TicketPriority.HIGH, TicketPriority.CRITICAL)),
        ),
        "resolved_last_7_days": _count(
            db, MaintenanceTicket.status.in_(DONE_STATUSES), MaintenanceTicket.updated_at >= week_ago
        ),
        "tickets_by_status": {s.value: by_status.get(s, 0) for s in TicketStatus},
        "tickets_by_priority": {p.value: by_priority.get(p, 0) for p in TicketPriority},
    }


def get_maintenance_summary(db: Session, days: int = 14) -> dict:
    today = datetime.now(UTC).date()
    start = today - timedelta(days=days - 1)
    since = datetime.combine(start, datetime.min.time(), tzinfo=UTC)

    rows = db.execute(
        select(MaintenanceTicket.created_at, MaintenanceTicket.updated_at, MaintenanceTicket.status).where(
            MaintenanceTicket.updated_at >= since
        )
    ).all()
    created, resolved = Counter(), Counter()
    for created_at, updated_at, status in rows:
        created[_as_utc(created_at).date()] += 1
        if status in DONE_STATUSES:
            resolved[_as_utc(updated_at).date()] += 1

    daily = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        daily.append({"day": day, "created": created[day], "resolved": resolved[day]})

    by_category = db.execute(
        select(MaintenanceTicket.issue_category, func.count())
        .group_by(MaintenanceTicket.issue_category)
        .order_by(func.count().desc())
    ).all()
    top_equipment = db.execute(
        select(Equipment.equipment_code, func.count(MaintenanceTicket.id))
        .join(MaintenanceTicket, MaintenanceTicket.equipment_id == Equipment.id)
        .group_by(Equipment.equipment_code)
        .order_by(func.count(MaintenanceTicket.id).desc())
        .limit(5)
    ).all()

    return {
        "days": days,
        "daily": daily,
        "by_category": [{"label": c.value, "count": n} for c, n in by_category],
        "top_equipment": [{"label": code, "count": n} for code, n in top_equipment],
    }
