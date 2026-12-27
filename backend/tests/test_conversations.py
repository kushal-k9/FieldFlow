from fastapi.testclient import TestClient

from app.modules.users.models import UserRole
from tests.conftest import auth, make_user


def test_conversation_crud(client: TestClient, technician):
    headers = auth(technician)
    created = client.post("/api/conversations", json={"title": "Pump issue"}, headers=headers)
    assert created.status_code == 201
    conversation_id = created.json()["id"]

    assert client.get("/api/conversations", headers=headers).json()["total"] == 1
    detail = client.get(f"/api/conversations/{conversation_id}", headers=headers).json()
    assert detail["title"] == "Pump issue" and detail["messages"] == []

    assert client.delete(f"/api/conversations/{conversation_id}", headers=headers).status_code == 204
    assert client.get(f"/api/conversations/{conversation_id}", headers=headers).status_code == 404


def test_users_cannot_see_each_others_conversations(client: TestClient, db, technician):
    other = make_user(db, UserRole.TECHNICIAN, "other@example.com")
    conversation_id = client.post("/api/conversations", json={}, headers=auth(other)).json()["id"]

    assert client.get(f"/api/conversations/{conversation_id}", headers=auth(technician)).status_code == 404
    assert client.get(f"/api/conversations/{conversation_id}/messages", headers=auth(technician)).status_code == 404
    assert client.delete(f"/api/conversations/{conversation_id}", headers=auth(technician)).status_code == 404
    assert client.get("/api/conversations", headers=auth(technician)).json()["total"] == 0


def test_messages_are_persisted_and_context_is_kept(client: TestClient, technician, fake_llm):
    fake_llm.script = ["Is the pump still running?", "Understood. What is the equipment code?"]
    headers = auth(technician)

    first = client.post("/api/voice/respond", json={"text": "The pump is making a loud noise"}, headers=headers)
    assert first.status_code == 200
    conversation_id = first.json()["conversation_id"]

    second = client.post(
        "/api/voice/respond",
        json={"text": "Yes but the vibration is getting worse", "conversation_id": conversation_id},
        headers=headers,
    )
    assert second.json()["reply"] == "Understood. What is the equipment code?"

    messages = client.get(f"/api/conversations/{conversation_id}/messages", headers=headers).json()
    assert [(m["role"], m["content"]) for m in messages] == [
        ("user", "The pump is making a loud noise"),
        ("assistant", "Is the pump still running?"),
        ("user", "Yes but the vibration is getting worse"),
        ("assistant", "Understood. What is the equipment code?"),
    ]

    # The second LLM request contained the earlier turns (conversation memory).
    contents = [m["content"] for m in fake_llm.requests[1]]
    assert "The pump is making a loud noise" in contents
    assert "Is the pump still running?" in contents

    # The first user message became the title.
    title = client.get(f"/api/conversations/{conversation_id}", headers=headers).json()["title"]
    assert title.startswith("The pump is making")
