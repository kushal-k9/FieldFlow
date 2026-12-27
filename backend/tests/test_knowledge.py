from fastapi.testclient import TestClient

from tests.conftest import auth

DOC = {
    "title": "Centrifugal pump vibration checklist",
    "content": "Check bearing temperature, coupling alignment and for cavitation noise before restarting.",
    "category": "troubleshooting",
}


def test_manager_adds_document_technician_cannot(client: TestClient, technician, supervisor, pump):
    assert client.post("/api/knowledge", json=DOC, headers=auth(technician)).status_code == 403
    response = client.post("/api/knowledge", json={**DOC, "equipment_id": pump.id}, headers=auth(supervisor))
    assert response.status_code == 201
    assert response.json()["equipment"]["equipment_code"] == "PUMP-301"


def test_document_for_missing_equipment_returns_404(client: TestClient, supervisor):
    assert client.post("/api/knowledge", json={**DOC, "equipment_id": 42}, headers=auth(supervisor)).status_code == 404


def test_search_and_list(client: TestClient, technician, supervisor, pump):
    client.post("/api/knowledge", json={**DOC, "equipment_id": pump.id}, headers=auth(supervisor))
    client.post(
        "/api/knowledge",
        json={"title": "Boiler start-up", "content": "Purge the combustion chamber first.", "category": "procedure"},
        headers=auth(supervisor),
    )

    results = client.get("/api/knowledge/search", params={"q": "pump vibration"}, headers=auth(technician)).json()
    assert [d["title"] for d in results] == [DOC["title"]]

    scoped = client.get(
        "/api/knowledge/search", params={"q": "bearing", "equipment_code": "PUMP-301"}, headers=auth(technician)
    ).json()
    assert len(scoped) == 1

    assert client.get("/api/knowledge", headers=auth(technician)).json()["total"] == 2
    filtered = client.get("/api/knowledge", params={"category": "procedure"}, headers=auth(technician)).json()
    assert filtered["total"] == 1


def test_search_with_unknown_equipment_returns_404(client: TestClient, technician):
    response = client.get("/api/knowledge/search", params={"q": "noise", "equipment_code": "X-1"}, headers=auth(technician))
    assert response.status_code == 404
