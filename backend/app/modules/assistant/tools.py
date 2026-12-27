"""Backend tools the LLM may request through function calling.

The model never touches the database: it can only *ask* for one of these tools by name.
Every request is validated with a Pydantic model, checked against the user's permissions
by the same services the REST API uses, and consequential actions need confirmation.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.modules.conversations.models import Conversation
from app.modules.equipment import service as equipment_service
from app.modules.equipment.schemas import EquipmentRead, normalize_equipment_code
from app.modules.knowledge import service as knowledge_service
from app.modules.tickets import repository as ticket_repo
from app.modules.tickets import service as ticket_service
from app.modules.tickets.models import IssueCategory, TicketPriority, TicketStatus
from app.modules.tickets.schemas import TicketCreate, TicketRead, TicketUpdate
from app.modules.users.models import User


@dataclass
class ToolContext:
    db: Session
    user: User
    conversation: Conversation


# --------------------------------------------------------------------------- argument models


class ToolArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class CreateTicketArgs(ToolArgs):
    equipment_code: str = Field(min_length=2, max_length=50, description="Equipment code, e.g. PUMP-301")
    title: str = Field(min_length=3, max_length=200, description="Short summary of the problem")
    description: str = Field(min_length=3, max_length=5000, description="What the technician reported, in their words")
    priority: TicketPriority
    location: str | None = Field(default=None, max_length=150, description="Where the equipment is, if mentioned")
    issue_category: IssueCategory = IssueCategory.OTHER
    ai_summary: str | None = Field(
        default=None, max_length=2000, description="Your brief assessment and suggested next steps"
    )
    confirmed: bool = Field(default=False, description="true only after the technician explicitly said yes")


class EquipmentCodeArgs(ToolArgs):
    equipment_code: str = Field(min_length=2, max_length=50)


class SearchHistoryArgs(ToolArgs):
    equipment_code: str = Field(min_length=2, max_length=50)
    query: str | None = Field(default=None, max_length=200, description="Optional keywords, e.g. 'bearing'")


class UpdateTicketStatusArgs(ToolArgs):
    ticket_number: str = Field(min_length=1, max_length=30, description="e.g. FF-00012")
    new_status: TicketStatus
    confirmed: bool = Field(default=False, description="true only after the technician explicitly said yes")


class SearchKnowledgeArgs(ToolArgs):
    query: str = Field(min_length=2, max_length=200, description="Symptoms or topic to look up")
    equipment_code: str | None = Field(default=None, max_length=50)


class TicketNumberArgs(ToolArgs):
    ticket_number: str = Field(min_length=1, max_length=30)


# --------------------------------------------------------------------------- handlers


def _ticket(ticket) -> dict[str, Any]:
    return TicketRead.model_validate(ticket).model_dump(mode="json")


def create_maintenance_ticket(ctx: ToolContext, args: CreateTicketArgs) -> dict[str, Any]:
    equipment = equipment_service.get_equipment_by_code(ctx.db, args.equipment_code)
    ticket = ticket_service.create_ticket(
        ctx.db,
        ctx.user,
        TicketCreate(
            equipment_id=equipment.id,
            title=args.title,
            description=args.description,
            priority=args.priority,
            issue_category=args.issue_category,
            location=args.location,
            conversation_id=ctx.conversation.id,
            ai_generated_summary=args.ai_summary,
        ),
    )
    return {"ok": True, "ticket": _ticket(ticket)}


def get_equipment_details(ctx: ToolContext, args: EquipmentCodeArgs) -> dict[str, Any]:
    equipment = equipment_service.get_equipment_by_code(ctx.db, args.equipment_code)
    return {"ok": True, "equipment": EquipmentRead.model_validate(equipment).model_dump(mode="json")}


def search_maintenance_history(ctx: ToolContext, args: SearchHistoryArgs) -> dict[str, Any]:
    equipment = equipment_service.get_equipment_by_code(ctx.db, args.equipment_code)
    tickets = ticket_repo.search_history(ctx.db, equipment.id, args.query)
    return {
        "ok": True,
        "equipment_code": equipment.equipment_code,
        "count": len(tickets),
        "tickets": [
            {k: v for k, v in _ticket(t).items() if k in {"ticket_number", "title", "description", "priority", "status", "created_at"}}
            for t in tickets
        ],
    }


def update_ticket_status(ctx: ToolContext, args: UpdateTicketStatusArgs) -> dict[str, Any]:
    ticket = ticket_service.get_ticket_by_number(ctx.db, args.ticket_number)
    previous = ticket.status.value
    ticket = ticket_service.update_ticket(ctx.db, ctx.user, ticket, TicketUpdate(status=args.new_status))
    return {"ok": True, "previous_status": previous, "ticket": _ticket(ticket)}


def search_knowledge_base(ctx: ToolContext, args: SearchKnowledgeArgs) -> dict[str, Any]:
    documents = knowledge_service.search_documents(ctx.db, args.query, args.equipment_code, limit=3)
    return {
        "ok": True,
        "source": "FieldFlow knowledge base (retrieved documents, not AI-generated)",
        "count": len(documents),
        "documents": [
            {"title": d.title, "category": d.category, "content": d.content[:1500]} for d in documents
        ],
    }


def get_ticket_details(ctx: ToolContext, args: TicketNumberArgs) -> dict[str, Any]:
    return {"ok": True, "ticket": _ticket(ticket_service.get_ticket_by_number(ctx.db, args.ticket_number))}


# --------------------------------------------------------------------------- pre-checks for confirmation
# Run *before* asking the user to confirm, so we never ask "shall I?" for something that would fail.


def _precheck_create(ctx: ToolContext, args: CreateTicketArgs) -> None:
    equipment_service.get_equipment_by_code(ctx.db, args.equipment_code)


def _precheck_update(ctx: ToolContext, args: UpdateTicketStatusArgs) -> None:
    ticket = ticket_service.get_ticket_by_number(ctx.db, args.ticket_number)
    ticket_service.ensure_can_update(ctx.user, ticket, TicketUpdate(status=args.new_status))


# --------------------------------------------------------------------------- registry


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    args_model: type[ToolArgs]
    handler: Callable[[ToolContext, Any], dict[str, Any]]
    requires_confirmation: bool = False
    precheck: Callable[[ToolContext, Any], None] | None = None
    # Identifies "the same action" across turns, so a confirmation matches what was proposed.
    confirmation_key: Callable[[Any], str] | None = None


TOOLS: dict[str, Tool] = {
    tool.name: tool
    for tool in [
        Tool(
            name="create_maintenance_ticket",
            description="Create a maintenance ticket. Requires the technician's explicit confirmation.",
            args_model=CreateTicketArgs,
            handler=create_maintenance_ticket,
            requires_confirmation=True,
            precheck=_precheck_create,
            confirmation_key=lambda a: normalize_equipment_code(a.equipment_code),
        ),
        Tool(
            name="get_equipment_details",
            description="Look up a piece of equipment by its code.",
            args_model=EquipmentCodeArgs,
            handler=get_equipment_details,
        ),
        Tool(
            name="search_maintenance_history",
            description="List previous maintenance tickets for a piece of equipment.",
            args_model=SearchHistoryArgs,
            handler=search_maintenance_history,
        ),
        Tool(
            name="update_ticket_status",
            description="Change a ticket's status. Requires the technician's explicit confirmation.",
            args_model=UpdateTicketStatusArgs,
            handler=update_ticket_status,
            requires_confirmation=True,
            precheck=_precheck_update,
            confirmation_key=lambda a: f"{a.ticket_number.upper().replace(' ', '')}:{a.new_status.value}",
        ),
        Tool(
            name="search_knowledge_base",
            description="Search troubleshooting documents. Use before giving equipment-specific guidance.",
            args_model=SearchKnowledgeArgs,
            handler=search_knowledge_base,
        ),
        Tool(
            name="get_ticket_details",
            description="Get the details and current status of a ticket by its number.",
            args_model=TicketNumberArgs,
            handler=get_ticket_details,
        ),
    ]
}


def _json_schema(model: type[BaseModel]) -> dict[str, Any]:
    """Pydantic schema -> compact JSON schema for the LLM (enum $refs inlined, titles removed)."""
    schema = model.model_json_schema()
    definitions = schema.pop("$defs", {})
    schema.pop("title", None)
    schema.pop("additionalProperties", None)
    for prop in schema["properties"].values():
        prop.pop("title", None)
        if ref := prop.pop("$ref", None):
            definition = definitions[ref.rsplit("/", 1)[-1]]
            prop.update({k: v for k, v in definition.items() if k != "title"})
    return schema


def tool_schemas() -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": _json_schema(tool.args_model),
            },
        }
        for tool in TOOLS.values()
    ]
