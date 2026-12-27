from fastapi.testclient import TestClient

from app.modules.users.models import UserRole
from tests.conftest import auth, make_user


def create_ticket(client, user, equipment_id, **overrides):
    payload = {
        "equipment_id": equipment_id,
        "title": "Loud noise from pump",
        "description": "Grinding noise and vibration getting worse",
        "priority": "high",
        "issue_category": "mechanical",
        **overrides,
    }
    return client.post("/api/tickets", json=payload, headers=auth(user))


def test_create_ticket(client: TestClient, technician, pump):
    response = create_ticket(client, technician, pump.id)
    assert response.status_code == 201
    body = response.json()
    assert body["ticket_number"].startswith("FF-")
    assert body["status"] == "open"
    assert body["location"] == "Floor 3, plant room"  # defaulted from equipment
    assert body["equipment"]["equipment_code"] == "PUMP-301"
    assert body["creator"]["id"] == technician.id


def test_create_ticket_for_missing_equipment_returns_404(client: TestClient, technician):
    assert create_ticket(client, technician, 999).status_code == 404


def test_create_ticket_validates_priority(client: TestClient, technician, pump):
    assert create_ticket(client, technician, pump.id, priority="urgent!!").status_code == 422


def test_cannot_link_someone_elses_conversation(client: TestClient, db, technician, pump):
    other = make_user(db, UserRole.TECHNICIAN, "other@example.com")
    conversation_id = client.post("/api/conversations", json={}, headers=auth(other)).json()["id"]
    response = create_ticket(client, technician, pump.id, conversation_id=conversation_id)
    assert response.status_code == 404


def test_list_and_filter_tickets(client: TestClient, technician, pump):
    create_ticket(client, technician, pump.id, priority="low", title="Paint peeling on housing")
    create_ticket(client, technician, pump.id, priority="critical")

    assert client.get("/api/tickets", headers=auth(technician)).json()["total"] == 2
    critical = client.get("/api/tickets", params={"priority": "critical"}, headers=auth(technician)).json()
    assert critical["total"] == 1
    searched = client.get("/api/tickets", params={"search": "paint"}, headers=auth(technician)).json()
    assert searched["items"][0]["title"] == "Paint peeling on housing"
    by_equipment = client.get("/api/tickets", params={"equipment_id": pump.id}, headers=auth(technician)).json()
    assert by_equipment["total"] == 2


def test_get_ticket_by_number(client: TestClient, technician, pump):
    number = create_ticket(client, technician, pump.id).json()["ticket_number"]
    response = client.get(f"/api/tickets/number/{number}", headers=auth(technician))
    assert response.status_code == 200 and response.json()["ticket_number"] == number
    assert client.get("/api/tickets/number/FF-99999", headers=auth(technician)).status_code == 404


def test_technician_updates_own_ticket(client: TestClient, technician, pump):
    ticket_id = create_ticket(client, technician, pump.id).json()["id"]
    response = client.patch(f"/api/tickets/{ticket_id}", json={"status": "in_progress"}, headers=auth(technician))
    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"


def test_technician_cannot_update_others_ticket(client: TestClient, db, technician, pump):
    other = make_user(db, UserRole.TECHNICIAN, "other@example.com")
    ticket_id = create_ticket(client, other, pump.id).json()["id"]
    response = client.patch(f"/api/tickets/{ticket_id}", json={"status": "resolved"}, headers=auth(technician))
    assert response.status_code == 403


def test_only_managers_can_close(client: TestClient, technician, supervisor, pump):
    ticket_id = create_ticket(client, technician, pump.id).json()["id"]
    assert client.patch(f"/api/tickets/{ticket_id}", json={"status": "closed"}, headers=auth(technician)).status_code == 403
    assert client.patch(f"/api/tickets/{ticket_id}", json={"status": "closed"}, headers=auth(supervisor)).status_code == 200


def test_dashboard_stats(client: TestClient, technician, pump):
    create_ticket(client, technician, pump.id, priority="critical")
    create_ticket(client, technician, pump.id, priority="low")

    stats = client.get("/api/dashboard/stats", headers=auth(technician)).json()
    assert stats["total_equipment"] == 1
    assert stats["total_tickets"] == 2
    assert stats["open_tickets"] == 2
    assert stats["high_priority_open"] == 1

    recent = client.get("/api/dashboard/recent-tickets", headers=auth(technician)).json()
    assert len(recent) == 2

    summary = client.get("/api/dashboard/maintenance-summary", headers=auth(technician)).json()
    assert len(summary["daily"]) == 14
    assert sum(day["created"] for day in summary["daily"]) == 2
    assert summary["top_equipment"] == [{"label": "PUMP-301", "count": 2}]
