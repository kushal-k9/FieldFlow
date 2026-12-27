from fastapi.testclient import TestClient

from tests.conftest import auth

NEW_EQUIPMENT = {
    "equipment_code": "hvac 12",
    "name": "Rooftop air handler",
    "location": "Roof, east side",
    "category": "hvac",
}


def test_supervisor_can_create_equipment(client: TestClient, supervisor):
    response = client.post("/api/equipment", json=NEW_EQUIPMENT, headers=auth(supervisor))
    assert response.status_code == 201
    assert response.json()["equipment_code"] == "HVAC-12"  # normalized
    assert response.json()["status"] == "operational"


def test_technician_cannot_create_equipment(client: TestClient, technician):
    response = client.post("/api/equipment", json=NEW_EQUIPMENT, headers=auth(technician))
    assert response.status_code == 403


def test_unauthenticated_cannot_list_equipment(client: TestClient):
    assert client.get("/api/equipment").status_code == 401


def test_duplicate_code_returns_409(client: TestClient, admin, pump):
    response = client.post("/api/equipment", json={**NEW_EQUIPMENT, "equipment_code": "pump-301"}, headers=auth(admin))
    assert response.status_code == 409


def test_list_search_and_filter(client: TestClient, admin, pump):
    client.post("/api/equipment", json=NEW_EQUIPMENT, headers=auth(admin))

    page = client.get("/api/equipment", headers=auth(admin)).json()
    assert page["total"] == 2 and page["pages"] == 1

    found = client.get("/api/equipment", params={"search": "roof"}, headers=auth(admin)).json()
    assert [e["equipment_code"] for e in found["items"]] == ["HVAC-12"]

    by_category = client.get("/api/equipment", params={"category": "pump"}, headers=auth(admin)).json()
    assert by_category["total"] == 1


def test_pagination(client: TestClient, admin):
    for i in range(5):
        client.post("/api/equipment", json={**NEW_EQUIPMENT, "equipment_code": f"GEN-{i}"}, headers=auth(admin))
    page = client.get("/api/equipment", params={"page": 2, "size": 2}, headers=auth(admin)).json()
    assert page["total"] == 5 and page["pages"] == 3 and len(page["items"]) == 2


def test_get_missing_equipment_returns_404(client: TestClient, technician):
    assert client.get("/api/equipment/999", headers=auth(technician)).status_code == 404


def test_patch_equipment(client: TestClient, supervisor, pump):
    response = client.patch(
        f"/api/equipment/{pump.id}", json={"status": "under_maintenance"}, headers=auth(supervisor)
    )
    assert response.status_code == 200
    assert response.json()["status"] == "under_maintenance"
    assert response.json()["name"] == "Chilled water pump"  # untouched


def test_patch_rejects_invalid_status(client: TestClient, supervisor, pump):
    response = client.patch(f"/api/equipment/{pump.id}", json={"status": "exploded"}, headers=auth(supervisor))
    assert response.status_code == 422
