from datetime import date

from pydantic import BaseModel


class DashboardStats(BaseModel):
    total_equipment: int
    equipment_needing_attention: int
    total_tickets: int
    open_tickets: int
    high_priority_open: int
    resolved_last_7_days: int
    tickets_by_status: dict[str, int]
    tickets_by_priority: dict[str, int]


class DailyCount(BaseModel):
    day: date
    created: int
    resolved: int


class NamedCount(BaseModel):
    label: str
    count: int


class MaintenanceSummary(BaseModel):
    days: int
    daily: list[DailyCount]
    by_category: list[NamedCount]
    top_equipment: list[NamedCount]
