"""AI agent: tool argument validation, permissions, and the confirmation rule."""

import json

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.ai.llm import ToolCall
from app.modules.assistant.agent import execute_tool
from app.modules.assistant.tools import ToolContext, tool_schemas
from app.modules.conversations.models import Conversation
from app.modules.tickets.models import MaintenanceTicket
from tests.conftest import auth

TICKET_ARGS = {
    "equipment_code": "pump 301",
    "title": "Loud noise and vibration",
    "description": "Pump is running but vibration is getting worse",
    "priority": "high",
    "issue_category": "mechanical",
}


def make_context(db, user) -> ToolContext:
    conversation = Conversation(user_id=user.id, title="test")
    db.add(conversation)
    db.commit()
    return ToolContext(db=db, user=user, conversation=conversation)


def call(name: str, args) -> ToolCall:
    return ToolCall(id="call_1", name=name, arguments=args if isinstance(args, str) else json.dumps(args))


def test_tool_schemas_cover_all_tools():
    names = {schema["function"]["name"] for schema in tool_schemas()}
    assert names == {
        "create_maintenance_ticket",
        "get_equipment_details",
        "search_maintenance_history",
        "update_ticket_status",
        "search_knowledge_base",
        "get_ticket_details",
    }


def test_unknown_tool_is_rejected(db, technician):
    output, event = execute_tool(make_context(db, technician), call("drop_tables", {}), turn_started_at=0)
    assert output["ok"] is False and "Unknown tool" in output["error"]


def test_invalid_json_arguments_are_rejected(db, technician):
    output, _ = execute_tool(make_context(db, technician), call("get_equipment_details", "{not json"), turn_started_at=0)
    assert output["ok"] is False and "Invalid arguments" in output["error"]


def test_invalid_enum_and_extra_fields_are_rejected(db, technician, pump):
    ctx = make_context(db, technician)
    output, _ = execute_tool(ctx, call("create_maintenance_ticket", {**TICKET_ARGS, "priority": "asap"}), turn_started_at=0)
    assert output["ok"] is False and "priority" in output["error"]

    output, _ = execute_tool(ctx, call("get_equipment_details", {"equipment_code": "PUMP-301", "sql": "DROP"}), turn_started_at=0)
    assert output["ok"] is False


def test_missing_equipment_is_reported_not_invented(db, technician):
    output, event = execute_tool(
        make_context(db, technician), call("get_equipment_details", {"equipment_code": "NOPE-1"}), turn_started_at=0
    )
    assert output == {"ok": False, "status": "error", "error": "No equipment with code NOPE-1 exists"}
    assert event.status == "error"


def test_get_equipment_details_normalizes_code(db, technician, pump):
    output, _ = execute_tool(
        make_context(db, technician), call("get_equipment_details", {"equipment_code": "pump 301"}), turn_started_at=0
    )
    assert output["ok"] and output["equipment"]["equipment_code"] == "PUMP-301"


def test_ticket_requires_confirmation_in_a_later_turn(db, technician, pump):
    ctx = make_context(db, technician)

    # The model tries to create the ticket straight away, even claiming confirmed=true.
    output, event = execute_tool(
        ctx, call("create_maintenance_ticket", {**TICKET_ARGS, "confirmed": True}), turn_started_at=10_000
    )
    assert output["status"] == "confirmation_required" and event.status == "confirmation_required"
    assert db.scalar(select(MaintenanceTicket)) is None

    # Next turn (after the user said yes), the confirmed call goes through.
    output, event = execute_tool(
        ctx, call("create_maintenance_ticket", {**TICKET_ARGS, "confirmed": True}), turn_started_at=20_000
    )
    assert output["ok"] is True and event.status == "done"
    assert output["ticket"]["conversation_id"] == ctx.conversation.id

    # The confirmation is used up: repeating the call can't create a duplicate.
    output, _ = execute_tool(
        ctx, call("create_maintenance_ticket", {**TICKET_ARGS, "confirmed": True}), turn_started_at=30_000
    )
    assert output["status"] == "confirmation_required"
    assert len(db.scalars(select(MaintenanceTicket)).all()) == 1


def test_no_confirmation_asked_for_missing_equipment(db, technician):
    output, _ = execute_tool(
        make_context(db, technician),
        call("create_maintenance_ticket", {**TICKET_ARGS, "equipment_code": "GHOST-9"}),
        turn_started_at=0,
    )
    assert output["status"] == "error" and "GHOST-9" in output["error"]


def test_technician_cannot_close_ticket_via_agent(client: TestClient, db, technician, pump):
    ticket = client.post(
        "/api/tickets",
        json={"equipment_id": pump.id, "title": "Noise", "description": "Loud noise", "priority": "low"},
        headers=auth(technician),
    ).json()
    output, _ = execute_tool(
        make_context(db, technician),
        call("update_ticket_status", {"ticket_number": ticket["ticket_number"], "new_status": "closed"}),
        turn_started_at=0,
    )
    assert output["ok"] is False and "supervisor" in output["error"]
