"""Voice endpoints and the full pipeline, with mocked STT, LLM and TTS providers."""

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.ai.providers import get_tts
from app.ai.tts import NullTTS
from app.main import app
from tests.conftest import auth

WEBM_AUDIO = b"\x1a\x45\xdf\xa3" + b"\x00" * 4000  # WebM signature + padding


def upload(data: bytes = WEBM_AUDIO, content_type: str = "audio/webm;codecs=opus"):
    return {"audio": ("clip.webm", data, content_type)}


def test_transcribe(client: TestClient, technician, fake_stt):
    response = client.post("/api/voice/transcribe", files=upload(), headers=auth(technician))
    assert response.status_code == 200
    assert response.json()["text"] == fake_stt.text


@pytest.mark.parametrize(
    ("data", "content_type", "message"),
    [
        (WEBM_AUDIO, "application/pdf", "Unsupported audio type"),
        (b"\x1a\x45\xdf\xa3" + b"\x00" * 10, "audio/webm", "too short"),
        (b"MZ" + b"\x00" * 5000, "audio/webm", "not a valid audio"),  # an .exe pretending to be audio
    ],
)
def test_invalid_audio_is_rejected(client: TestClient, technician, fake_stt, data, content_type, message):
    response = client.post("/api/voice/transcribe", files=upload(data, content_type), headers=auth(technician))
    assert response.status_code == 422
    assert message in response.json()["detail"]
    assert fake_stt.calls == 0  # never sent to the STT provider


def test_audio_too_large_is_rejected(client: TestClient, technician, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "MAX_AUDIO_BYTES", 2_000)
    response = client.post("/api/voice/transcribe", files=upload(), headers=auth(technician))
    assert response.status_code == 422 and "too large" in response.json()["detail"]


def test_voice_requires_login(client: TestClient):
    assert client.post("/api/voice/turn", files=upload()).status_code == 401


def test_synthesize_returns_wav(client: TestClient, technician):
    response = client.post("/api/voice/synthesize", json={"text": "Hello"}, headers=auth(technician))
    assert response.status_code == 200 and response.headers["content-type"] == "audio/wav"


def test_synthesize_unavailable_returns_503(client: TestClient, technician):
    app.dependency_overrides[get_tts] = lambda: NullTTS()
    response = client.post("/api/voice/synthesize", json={"text": "Hello"}, headers=auth(technician))
    assert response.status_code == 503


def test_full_voice_pipeline_creates_ticket_after_confirmation(client: TestClient, technician, pump, fake_llm, fake_stt):
    headers = auth(technician)
    ticket_args = {
        "equipment_code": "PUMP-301",
        "title": "Loud noise and vibration",
        "description": "Pump running, vibration getting worse",
        "priority": "high",
        "issue_category": "mechanical",
        "confirmed": True,
    }
    fake_llm.script = [
        # Turn 1: model checks the equipment, then proposes the ticket.
        [("get_equipment_details", {"equipment_code": "PUMP-301"})],
        [("create_maintenance_ticket", ticket_args)],  # -> backend says confirmation_required
        "I'll log a high priority ticket for PUMP-301 about the noise. Shall I go ahead?",
        # Turn 2: user says yes.
        [("create_maintenance_ticket", ticket_args)],
        "Done. Ticket FF-00001 has been created.",
    ]

    first = client.post("/api/voice/turn", files=upload(), headers=headers)
    assert first.status_code == 200, first.text
    body = first.json()
    assert body["transcript"] == fake_stt.text
    assert body["audio_base64"] and body["audio_mime"] == "audio/wav"
    assert [a["status"] for a in body["actions"]] == ["done", "confirmation_required"]
    assert client.get("/api/tickets", headers=headers).json()["total"] == 0

    fake_stt.text = "Yes, go ahead"
    second = client.post(
        "/api/voice/turn", files=upload(), data={"conversation_id": body["conversation_id"]}, headers=headers
    )
    assert second.status_code == 200, second.text
    action = second.json()["actions"][0]
    assert action["status"] == "done" and action["ticket_number"] == "FF-00001"

    tickets = client.get("/api/tickets", headers=headers).json()
    assert tickets["total"] == 1
    assert tickets["items"][0]["conversation_id"] == body["conversation_id"]

    # Tool results were fed back to the LLM as role="tool" messages.
    assert any(m["role"] == "tool" for m in fake_llm.requests[1])

    roles = [m["role"] for m in client.get(f"/api/conversations/{body['conversation_id']}/messages", headers=headers).json()]
    assert roles.count("user") == 2 and roles.count("assistant") == 2


def test_websocket_requires_valid_token(client: TestClient, technician):
    conversation_id = client.post("/api/conversations", json={}, headers=auth(technician)).json()["id"]

    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(f"/api/ws/conversations/{conversation_id}?token=bad") as ws:
            ws.receive_json()

    token = auth(technician)["Authorization"].split()[1]
    with client.websocket_connect(f"/api/ws/conversations/{conversation_id}?token={token}") as ws:
        assert ws.receive_json() == {"type": "connected", "conversation_id": conversation_id}
        ws.send_text("ping")
        assert ws.receive_json() == {"type": "pong"}


def test_websocket_receives_pipeline_events(client: TestClient, technician, fake_llm):
    headers = auth(technician)
    conversation_id = client.post("/api/conversations", json={}, headers=headers).json()["id"]
    token = headers["Authorization"].split()[1]
    fake_llm.script = ["Is the pump still running?"]

    with client.websocket_connect(f"/api/ws/conversations/{conversation_id}?token={token}") as ws:
        ws.receive_json()  # connected
        client.post("/api/voice/turn", files=upload(), data={"conversation_id": conversation_id}, headers=headers)
        types = [ws.receive_json()["type"] for _ in range(6)]
    assert types == ["transcribing", "transcript", "thinking", "reply", "synthesizing", "done"]
