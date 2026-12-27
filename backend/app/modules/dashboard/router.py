from fastapi import APIRouter, Query

from app.db.session import DbSession
from app.modules.auth.dependencies import CurrentUser
from app.modules.dashboard import service
from app.modules.dashboard.schemas import DashboardStats, MaintenanceSummary
from app.modules.tickets import repository as ticket_repo
from app.modules.tickets.schemas import TicketRead

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStats)
def stats(db: DbSession, _: CurrentUser):
    return service.get_stats(db)


@router.get("/recent-tickets", response_model=list[TicketRead])
def recent_tickets(db: DbSession, _: CurrentUser, limit: int = Query(6, ge=1, le=20)):
    return list(db.scalars(ticket_repo.list_query().limit(limit)))


@router.get("/maintenance-summary", response_model=MaintenanceSummary)
def maintenance_summary(db: DbSession, _: CurrentUser, days: int = Query(14, ge=7, le=90)):
    return service.get_maintenance_summary(db, days)
